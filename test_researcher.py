# test_researcher.py
import json
from agents.researcher import run_researcher

plan = json.load(open("output/plan.json"))
research = run_researcher(plan)

print(f"Sources: {len(research['sources'])}")
print(f"Verified facts: {len(research['facts'])}")
print(f"Rejected facts: {len(research['rejected'])}\n")
for fact in research["facts"]:
    print(f"[{fact['source_id']}] {fact['fact']}")

print("\n--- REJECTED (with quotes) ---")
for r in research["rejected"]:
    print(f"[{r.get('source_id')}] {r.get('fact')}")
    print(f"    quote: {r.get('evidence_quote')}")
    print(f"    reason: {r.get('reason')}\n")

json.dump(research, open("output/research.json", "w"), indent=2)