# test_planner.py
import json
from agents.planner import run_planner

with open("brand.json") as f:
    brand = json.load(f)

plan = run_planner(brand)
print(json.dumps(plan, indent=2))

with open("output/plan.json", "w") as f:
    json.dump(plan, f, indent=2)