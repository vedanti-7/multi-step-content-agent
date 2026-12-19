# agents/reviewer.py
import re
from llm import call_llm, MODEL_STRONG
from utils import parse_json, strip_citations

TAG = re.compile(r"\[S(\d+)\]")
FACT_SIGNAL = re.compile(
    r"\d|%|\b(studies|study|research|survey|scientists?|experts?|doctors?|proven|according to|statistics|percent)\b",
    re.I,
)
BANNED = re.compile(r"\b(essential|guarantee[sd]?|cures?|prevents?|proven|perfect|miracle)\b", re.I)
DETAIL = re.compile(r"[\w-]*\d[\w%-]*|[\w-]*[A-Z][\w-]*[A-Z][\w-]*")   # numbers, and tokens like GORE-TEX / Dri-FIT

def _norm(t: str) -> str:
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", t).strip().lower()

def _evidence_text(research: dict, tags: list[str]) -> str:
    return _norm(" ".join(f["evidence_quote"] for f in research["facts"] if f["source_id"] in tags))

BLOG_MIN_WORDS, BLOG_MAX_WORDS = 300, 500
VALID_VERDICTS = {"unsupported", "overgeneralized", "misattributed", "unsourced_claim"}

SYSTEM = """You are the REVIEWER in a content-production pipeline.
You receive (1) SOURCE EVIDENCE: verbatim quotes from each source, grouped by source ID,
and (2) numbered SENTENCES from a draft. You must give a verdict for EVERY sentence.

Verdicts:
- "supported": the cited evidence itself states what the sentence claims.
- "unsupported": the sentence cites a source, but the quote does not state the claim.
  Product names, materials, technologies, numbers and effects in the sentence must appear in the quote.
- "overgeneralized": evidence about one product, group or situation is presented as true of a whole range or everyone.
- "misattributed": a statistic or property is attached to the wrong subject
  (e.g. a property of a material presented as the effect of a brand's apparel).
- "unsourced_claim": no source tag, but it states a specific verifiable fact.
- "not_a_claim": motivation, question, call to action, hashtag, or a generic instruction with no checkable claim.

For each sentence first write "evidence_says": what the cited quote(s) actually say, in a few words
("none" if no tag), THEN compare it with the sentence, THEN give the verdict.
Use ONLY the evidence given; never outside knowledge.

Return ONLY JSON:
{"checks": [{"id": "blog-1", "evidence_says": "...", "verdict": "supported", "reason": "one short sentence"}]}
Include every sentence ID exactly once."""


def split_sentences(text: str) -> list[str]:
    parts = []
    for block in re.split(r"\n+", text):
        block = block.strip()
        if not block:
            continue
        for s in re.split(r'(?<=[.!?])\s+(?=[A-Z#"\'])', block):
            s = s.strip()
            if not s:
                continue
            if re.fullmatch(r"(\s*\[S\d+\])+[.!?]?", s) and parts:   # orphan tag -> merge into previous
                parts[-1] += " " + s
            else:
                parts.append(s)
    return parts


def collect_sentences(pack: dict) -> list[dict]:
    items = [("blog", pack["blog"]["body"])]
    items += [(f"social-{i}", p["text"]) for i, p in enumerate(pack["social_posts"], 1)]
    items.append(("newsletter", pack["newsletter"]["body"]))
    out = []
    for loc, text in items:
        for n, s in enumerate(split_sentences(text), 1):
            out.append({"id": f"{loc}-{n}", "location": loc, "text": s,
                        "tags": [f"S{t}" for t in TAG.findall(s)]})
    return out


def mechanical_checks(sentences, pack, research, brand) -> list[dict]:
    issues = []
    sources = research["sources"]
    brand_re = re.compile(rf"\b({re.escape(brand['name'])}|our|we)\b", re.I)

    def add(check, s, reason):
        issues.append({"layer": "mechanical", "check": check, "id": s["id"],
                       "sentence": s["text"], "reason": reason})

    for s in sentences:
        text = s["text"]
        known = [t for t in s["tags"] if t in sources]
        if known:
            ev = _evidence_text(research, known)
            clean = re.sub(r"\[S\d+\]|#\w+", "", text)          # ignore tags and hashtags
            missing = sorted({d for d in DETAIL.findall(clean) if _norm(d) not in ev})
            if missing:
                add("detail_not_in_evidence", s, f"details not found in the cited evidence: {missing}")
        for t in s["tags"]:
            if t not in sources:
                add("unknown_source", s, f"[{t}] does not exist in the source registry")
        if not s["tags"] and FACT_SIGNAL.search(text):
            add("unsourced_claim", s, "contains a number or authority phrase but has no [S#] tag")
        if known and brand_re.search(text) and all(sources[t]["type"] == "third_party" for t in known):
            add("brand_claim_third_party", s, "claim about the brand rests only on third-party sources")
        m = BANNED.search(text)
        if m:
            add("banned_language", s, f"uses banned word '{m.group(0)}'")
        for c in brand.get("competitors", []):
            if re.search(rf"\b{re.escape(c)}\b", text, re.I):
                add("competitor_mention", s, f"mentions competitor '{c}'")

    words = len(strip_citations(pack["blog"]["body"]).split())
    if not BLOG_MIN_WORDS <= words <= BLOG_MAX_WORDS:
        issues.append({"layer": "mechanical", "check": "blog_length", "id": "blog", "sentence": "",
                       "reason": f"blog is {words} words (target {BLOG_MIN_WORDS}-{BLOG_MAX_WORDS})"})
    if len(pack["social_posts"]) != 3:
        issues.append({"layer": "mechanical", "check": "social_count", "id": "social", "sentence": "",
                       "reason": f"{len(pack['social_posts'])} social posts (need exactly 3)"})
    return issues

def _evidence_block(research, sentences) -> str:
    ids = {t for s in sentences for t in s["tags"] if t in research["sources"]}
    lines = []
    for sid in sorted(ids, key=lambda x: int(x[1:])):
        src = research["sources"][sid]
        lines.append(f"[{sid}] ({src['type']}) {src['title']}")
        quotes = [f["evidence_quote"] for f in research["facts"] if f["source_id"] == sid]
        if not quotes:
            lines.append("   (no verified evidence for this source)")
        for q in quotes:
            lines.append(f'   evidence: "{q}"')
    return "\n".join(lines)


def semantic_checks(sentences, research) -> list[dict]:
    if not sentences:
        return []
    by_id = {s["id"]: s for s in sentences}

    def ask(batch):
        user = (
            "SOURCE EVIDENCE:\n" + _evidence_block(research, batch) +
            "\n\nSENTENCES:\n" + "\n".join(f"[{s['id']}] {s['text']}" for s in batch) +
            "\n\nReturn JSON."
        )
        raw = call_llm(SYSTEM, user, max_tokens=4000, json_mode=True, model=MODEL_STRONG)
        return parse_json(raw).get("checks", [])

    checks = ask(sentences)
    missing = [s for s in sentences if s["id"] not in {c.get("id") for c in checks}]
    if missing:                                   # second pass for skipped sentences only
        checks += ask(missing)
    seen = {c.get("id") for c in checks}
    still = [i for i in by_id if i not in seen]
    print(f"  LLM reviewed {len(seen & set(by_id))}/{len(by_id)} sentences" + (f" (missed: {still})" if still else ""))
    
    issues = []
    for c in checks:
        if c.get("id") in by_id and c.get("verdict") in VALID_VERDICTS:
            issues.append({"layer": "llm", "check": c["verdict"], "id": c["id"],
                           "sentence": by_id[c["id"]]["text"],
                           "reason": f"evidence says: {c.get('evidence_says', '?')} | {c.get('reason', '')}"})
    return issues


def run_reviewer(pack: dict, research: dict, brand: dict, use_llm: bool = True) -> dict:
    sentences = collect_sentences(pack)
    issues = mechanical_checks(sentences, pack, research, brand)
    if use_llm:
        issues += semantic_checks(sentences, research)
    by_check = {}
    for i in issues:
        by_check[i["check"]] = by_check.get(i["check"], 0) + 1
    return {
        "verdict": "approved" if not issues else "needs_revision",   # decided by code, not the LLM
        "sentences_checked": len(sentences),
        "issue_count": len(issues),
        "by_check": by_check,
        "issues": issues,
    }