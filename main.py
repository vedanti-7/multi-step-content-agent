# main.py
import json, os, sys, time
from agents.planner import run_planner
from agents.researcher import run_researcher
from agents.writer import run_writer, run_revision
from agents.reviewer import run_reviewer
from render import render_markdown
from utils import clean_brand        # add to the imports
MIN_FACTS = 3                        # add below MAX_REVISIONS

OUT = "output"
MAX_REVISIONS = 1

def _save(name, data):
    os.makedirs(OUT, exist_ok=True)
    with open(f"{OUT}/{name}", "w") as f:
        if isinstance(data, str):
            f.write(data)
        else:
            json.dump(data, f, indent=2)


def run_pipeline(brand: dict, reuse_research: bool = False, progress=lambda stage, data=None: None) -> dict:
    """Runs planner -> researcher -> writer -> reviewer (-> revise -> re-review).
    `progress(stage, data)` is called after each stage, so a UI can display it live."""
    brand = clean_brand(brand)
    t0 = time.time()

    if reuse_research:                                  # dev shortcut: skip planner + researcher
        plan = json.load(open(f"{OUT}/plan.json"))
        research = json.load(open(f"{OUT}/research.json"))
    else:
        plan = run_planner(brand)
        _save("plan.json", plan)
    progress("planner", plan)

    if not reuse_research:
        research = run_researcher(plan, brand_domains=[brand.get("domain", "nike.com")])
        _save("research.json", research)
    progress("researcher", research)

    if len(research["facts"]) < MIN_FACTS:
        raise ValueError(f"not enough verified facts ({len(research['facts'])} < {MIN_FACTS}); "
                        "refusing to write content without sources")

    draft = run_writer(brand, plan, research)
    _save("draft.json", draft)
    progress("writer", draft)

    review_initial = run_reviewer(draft, research, brand)
    _save("review_initial.json", review_initial)
    progress("reviewer", review_initial)

    final, review_final = draft, review_initial
    for _ in range(MAX_REVISIONS):
        if not review_final["issues"]:
            break
        final = run_revision(brand, plan, research, final, review_final["issues"])
        review_final = run_reviewer(final, research, brand)
        progress("revision", {"pack": final, "review": review_final})

    _save("final_pack.json", final)
    _save("review_final.json", review_final)
    _save("content_pack.md", render_markdown(final, research, clean=True))
    _save("content_pack_cited.md", render_markdown(final, research, clean=False))

    summary = {
        "seconds": round(time.time() - t0, 1),
        "sources": len(research["sources"]),
        "facts_verified": len(research["facts"]),
        "facts_rejected": len(research["rejected"]),
        "issues_initial": review_initial["issue_count"],
        "issues_final": review_final["issue_count"],
        "final_verdict": review_final["verdict"],
    }
    _save("run_summary.json", summary)
    return {"plan": plan, "research": research, "draft": draft, "review_initial": review_initial,
            "final": final, "review_final": review_final, "summary": summary}

if __name__ == "__main__":
    brand = json.load(open("brand.json"))
    result = run_pipeline(brand, reuse_research="--reuse-research" in sys.argv,
                          progress=lambda stage, data=None: print(f"✓ {stage} done"))
    print("\nSUMMARY:", json.dumps(result["summary"], indent=2))
    print("Pack saved to output/content_pack.md")