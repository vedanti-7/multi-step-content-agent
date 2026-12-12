# test_writer.py
import json, re
from agents.writer import run_writer

brand = json.load(open("brand.json"))
plan = json.load(open("output/plan.json"))
research = json.load(open("output/research.json"))

pack = run_writer(brand, plan, research)
json.dump(pack, open("output/draft.json", "w"), indent=2)

print("=== BLOG:", pack["blog"]["title"], "===\n", pack["blog"]["body"])
print("\n=== SOCIAL ===")
for p in pack["social_posts"]:
    print(f"[{p['platform']}] {p['text']}\n")
print("=== NEWSLETTER:", pack["newsletter"]["subject"], "===\n", pack["newsletter"]["body"])

tags = re.findall(r"\[S(\d+)\]", json.dumps(pack))
unknown = sorted({t for t in tags if f"S{t}" not in research["sources"]})
print(f"\nCitations used: {len(tags)} | unique sources: {len(set(tags))} | unknown IDs: {unknown}")