# Weekly Content Pack Agent

A multi-step agent (planner → researcher → writer → reviewer) that produces a weekly content pack
(blog draft, 3 social posts, newsletter) for a brand, logs every tool call, and flags claims
that lack source support.

> Demo project using Nike as an example brand. Practice exercise, not real brand marketing.

## Pipeline

Brand brief → Planner → Researcher → Writer → Reviewer → (one revision round) → Content pack
Every search and LLM call is logged to `logs/tool_calls.jsonl`.

- **Planner:** picks the weekly topic and research questions as JSON.
- **Researcher:** runs web searches (Tavily), builds a numbered source registry (S1, S2…), and extracts facts.
  Python verifies that each evidence quote really appears in the source text; failures are rejected.
- **Writer:** writes the pack using only verified facts, tagging every claim with `[S#]`.
- **Reviewer:** two layers (below). It sends flagged issues back to the writer for one revision.

## The reviewer

| Layer | Method | Catches |
|---|---|---|
| Mechanical | plain Python | untagged stats, nonexistent `[S#]` tags, banned words, competitor names, brand claims backed only by third-party sources, details (e.g. "GORE-TEX") missing from the cited quote, blog length |
| Semantic | one LLM call that gives a verdict for every sentence | claims the cited quote doesn't support, over-generalization, misattributed statistics |

The final verdict is decided by code, not by the LLM.

## Results (final fresh run, cache off)

- Tool calls logged: **20** (10 LLM, 10 web searches), **0 errors**, 0 cached replays
- Tokens: 12,381 prompt / 5,546 completion; run time 73.7s
- Research: 17 sources, 17 verified facts, 9 rejected (quote not found in source)
- Reviewer, first draft: **5 catches** (2 unsupported claims, 2 banned words, 1 blog length)
- After one revision: 3 remaining, verdict `needs_revision`

Example catches:
- A sentence claimed a "GORE-TEX upper," but the cited quote only said "a waterproof upper" (caught by both layers).
- A sentence applied a "30% carbon reduction" (a property of recycled polyester vs. virgin) to Nike's whole apparel line (caught as misattributed).
- A sentence praised shoe "traction" while the cited evidence only mentioned cushioning (caught as unsupported).

Evidence files are in `sample_run/`.

## Design decisions

- **Plain Python instead of LangChain/LangGraph:** the flow is linear, and I wanted full control over logging.
- **Quote verification in code:** the LLM can fabricate quotes, so Python checks them.
- **Reviewer checks quotes, not summaries:** my first version compared sentences with the researcher's paraphrased facts and missed errors that were already in the paraphrase.
- **Mechanical checks first:** they are free and deterministic; the LLM only adds judgment.
- **Cost control:** disk cache for development, token tracking, and a short blog target because limited verified facts means padding creates unsupported claims.

## Limitations

- The LLM reviewer is a helper, not a guarantee. In testing it caught planted errors but missed subtler issues in a real draft.
- The banned-word check is strict and can flag harmless uses (e.g. "prevents snow from entering").
- Only one revision round, so the final pack may still have flagged issues.
- Titles and subject lines are not reviewed.
- Search results vary between runs, and some sources are third-party blogs.
- The blog came out below the word-count target in the final run.

## Run it

```bash
python3 -m venv .venv-contentpack && source .venv-contentpack/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add your API keys
python3 main.py
```

## Built with AI assistance

I built this with an AI assistant as a learning project. I wrote and ran every component,
tested it, and debugged it (for example, the reviewer's recall problem described above).
## Run the UI
```bash
streamlit run app.py
```
(Use Chrome or an up-to-date browser; older Safari may show a blank page.)
