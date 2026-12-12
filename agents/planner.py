# agents/planner.py
import json
from llm import call_llm
from utils import parse_json, require_keys

SYSTEM = """You are the PLANNER in a content-production pipeline.
Your job: decide what this week's content pack should be about and what
must be researched. You do NOT write content and you do NOT state facts.

Return ONLY a JSON object with exactly these keys:
{
  "topic": "short topic title",
  "angle": "one sentence: the unique point of view",
  "research_questions": ["3 to 5 specific, factual, searchable questions"],
  "content_requirements": {
    "blog": "one sentence describing the blog post",
    "social_posts": ["three one-line descriptions, one per post"],
    "newsletter": "one sentence describing the newsletter"
  }
}

Rules:
- Research questions must be answerable with verifiable facts (stats, dates,
  programs, published guidance), not opinions.
- Prefer questions answerable from authoritative sources (health organizations,
  sports medicine bodies, the brand's own published pages).
- No "best product" rankings or comparisons with competitors.
- At least 2 questions must be specific to the brand's own products or programs.
- Respect the brand's voice, pillars, and claims_policy.
- Do not invent statistics, quotes, or product claims."""

def run_planner(brand: dict) -> dict:
    user = (
        "BRAND BRIEF:\n"
        f"{json.dumps(brand, indent=2)}\n\n"
        "Produce this week's plan as JSON."
    )
    raw = call_llm(SYSTEM, user, max_tokens=1000, json_mode=True)
    plan = parse_json(raw)
    require_keys(plan, ["topic", "angle", "research_questions", "content_requirements"], "planner")
    if len(plan["content_requirements"].get("social_posts", [])) != 3:
        raise ValueError("planner must plan exactly 3 social posts")
    return plan