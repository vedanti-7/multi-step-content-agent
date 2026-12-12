# test_llm.py
from llm import call_llm

print(call_llm(
    system="You are a concise assistant.",
    user="In one sentence, what is a content calendar?"
))