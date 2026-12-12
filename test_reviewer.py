# test_reviewer.py
import json
from agents.reviewer import run_reviewer

brand = json.load(open("brand.json"))
old_research = json.load(open("sample_run/before_fixes/research.json"))
old_draft = json.load(open("sample_run/before_fixes/draft.json"))

def show(title, review):
    print(f"\n===== {title} =====")
    print(f"verdict: {review['verdict']} | sentences: {review['sentences_checked']} | issues: {review['issue_count']}")
    print("by check:", review["by_check"])
    for i in review["issues"]:
        print(f"  [{i['layer']}/{i['check']}] {i['id']}: {i['sentence'][:90]}\n      -> {i['reason']}")

# TEST A: planted mechanical errors (free)
third_party = next(sid for sid, s in old_research["sources"].items() if s["type"] == "third_party")
planted = {
    "blog": {"title": "Planted", "body": (
        "Studies show 80% of runners quit in winter. Layering traps heat [S1]. "
        "Nike shoes are the best and guarantee no injuries [S99]. Adidas makes warm jackets too. "
        f"Nike's jackets are the warmest ever made [{third_party}].")},
    "social_posts": [{"platform": "Instagram", "text": "Run now!"},
                     {"platform": "X", "text": "Warm up [S10]."},
                     {"platform": "LinkedIn", "text": "Hello"}],
    "newsletter": {"subject": "s", "body": "Stay warm [S1]."},
}
show("TEST A: planted mechanical errors", run_reviewer(planted, old_research, brand, use_llm=False))

# TEST C: planted SEMANTIC errors (1 LLM call). The LLM layer must catch these.
semantic_plant = {
    "blog": {"title": "Planted semantic", "body": (
        "Nike's winter shoes use a GORE-TEX upper [S5]. "
        "Nike's winter apparel cuts your carbon footprint by 30% [S18]. "
        "Layering traps heat [S1].")},
    "social_posts": [{"platform": "Instagram", "text": "Layer up [S1]."},
                     {"platform": "X", "text": "Stay warm [S1]."},
                     {"platform": "LinkedIn", "text": "Run safe [S10]."}],
    "newsletter": {"subject": "s", "body": "Winter running supports fitness [S15]."},
}
show("TEST C: planted semantic errors (LLM)", run_reviewer(semantic_plant, old_research, brand))

# TEST B: real old draft, full review (1 LLM call)
review = run_reviewer(old_draft, old_research, brand)
show("TEST B: real draft (mechanical + LLM)", review)
json.dump(review, open("output/review_v1_test.json", "w"), indent=2)