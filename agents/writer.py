# agents/writer.py
import json
from llm import call_llm, MODEL_STRONG
from utils import parse_json, require_keys

OUTPUT_SHAPE = """Return ONLY a JSON object with exactly these keys:
{
  "blog": {"title": "...", "body": "markdown, 300-500 words"},
  "social_posts": [
    {"platform": "Instagram", "text": "..."},
    {"platform": "X", "text": "..."},
    {"platform": "LinkedIn", "text": "..."}
  ],
  "newsletter": {"subject": "...", "body": "150-250 words"}
}"""

RULES = """CITATION RULES (most important):
- Every factual claim ends with the tag of the fact's source, e.g. "Layering traps heat [S1]."
  Use [S1][S3] if two sources support it.
- State ONLY what a listed fact says. Do not add product names, materials, technologies, numbers,
  or effects that are not in the fact text.
- Copy numbers exactly. Never round, combine, or extrapolate.
- Keep every statistic attached to the subject the fact names (e.g. a property of a material
  is not an effect of the brand's product).
- Claims about the brand's own products or sustainability must use facts from sources of type "official".
  If only third_party facts exist, leave the claim out.
- Never generalize one product's feature to a whole range unless the fact says so.
- Motivational lines, questions and calls to action are not facts and need no tag.

BRAND RULES:
- Follow the brand's voice, audience and 'avoid' list. Never mention competitors.
- No medical advice. Never use: essential, perfect, prevents, guaranteed, cure, proven.
  Prefer "can help". Frame safety content as general awareness."""

SYSTEM = ("You are the WRITER in a content-production pipeline.\n"
          "You write a weekly content pack for a brand using ONLY the verified facts provided.\n\n"
          + OUTPUT_SHAPE + "\n\n" + RULES)

REVISE_SYSTEM = ("You are the WRITER revising a draft after a REVIEWER flagged problems.\n"
                 "Fix EVERY flagged issue: rewrite the sentence so it matches the facts exactly, or delete it "
                 "if no verified fact supports it. Change only what is needed. Do not add new claims. "
                 "Keep exactly 3 social posts and the same structure.\n\n"
                 + OUTPUT_SHAPE + "\n\n" + RULES)


def _facts_block(research: dict) -> str:
    return "\n".join(
        f"[{f['source_id']}] ({research['sources'][f['source_id']]['type']}) {f['fact']}"
        for f in research["facts"]
    )


def _validate(pack: dict) -> dict:
    require_keys(pack, ["blog", "social_posts", "newsletter"], "writer")
    if len(pack["social_posts"]) != 3:
        raise ValueError("writer must produce exactly 3 social posts")
    return pack


def run_writer(brand: dict, plan: dict, research: dict) -> dict:
    user = (f"BRAND BRIEF:\n{json.dumps(brand, indent=2)}\n\n"
            f"PLAN:\n{json.dumps(plan, indent=2)}\n\n"
            f"VERIFIED FACTS:\n{_facts_block(research)}\n\nWrite the content pack as JSON.")
    raw = call_llm(SYSTEM, user, max_tokens=3000, json_mode=True, model=MODEL_STRONG)
    return _validate(parse_json(raw))


def run_revision(brand: dict, plan: dict, research: dict, pack: dict, issues: list[dict]) -> dict:
    issue_lines = "\n".join(f"- [{i['id']}] \"{i['sentence']}\" -> {i['check']}: {i['reason']}" for i in issues)
    user = (f"BRAND BRIEF:\n{json.dumps(brand, indent=2)}\n\n"
            f"VERIFIED FACTS:\n{_facts_block(research)}\n\n"
            f"CURRENT DRAFT:\n{json.dumps(pack, indent=2)}\n\n"
            f"REVIEWER ISSUES TO FIX:\n{issue_lines}\n\nReturn the corrected content pack as JSON.")
    raw = call_llm(REVISE_SYSTEM, user, max_tokens=3000, json_mode=True, model=MODEL_STRONG)
    return _validate(parse_json(raw))