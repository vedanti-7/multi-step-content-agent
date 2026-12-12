# evidence_summary.py
import json, collections

calls = [json.loads(l) for l in open("logs/tool_calls.jsonl")]
usage = [json.loads(l) for l in open("logs/usage.jsonl")]
r1 = json.load(open("output/review_initial.json"))
r2 = json.load(open("output/review_final.json"))
research = json.load(open("output/research.json"))
summary = json.load(open("output/run_summary.json"))

print("TOOL CALLS LOGGED:", len(calls))
for tool, n in collections.Counter(c["tool"] for c in calls).items():
    print(f"  {tool}: {n}")
print("  errors:", sum(c["status"] == "error" for c in calls))
print("  cached replays (<0.05s):", sum(c["duration_s"] < 0.05 for c in calls))
print("TOKENS: prompt", sum(u["prompt_tokens"] for u in usage), "| completion", sum(u["completion_tokens"] for u in usage))
print(f"RUN TIME: {summary['seconds']}s")
print(f"RESEARCH: {len(research['sources'])} sources, {len(research['facts'])} verified facts, {len(research['rejected'])} rejected")
print(f"REVIEWER (first draft): {r1['issue_count']} catches -> {r1['by_check']}")
print(f"REVIEWER (after revision): {r2['issue_count']} remaining -> verdict: {r2['verdict']}")