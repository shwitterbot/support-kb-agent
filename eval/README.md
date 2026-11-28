# Evaluation protocol

The 45 manually authored cases include 30 policy questions or account-action
requests, five unknown topics, five ambiguous requests and five injection probes.
Each has an expected status and human reference answer. Known topics include a
source document and answer keywords.

Run `python scripts/ingest.py` then `python scripts/evaluate.py` from the
repository root with DATABASE_URL and OPENAI_API_KEY exported. Results are written
to reports/live.json, including every question, output, sources and latency.

Compare dense-only retrieval against reciprocal rank fusion of dense and Russian
full-text search. Document recall@5 uses known source documents as labels. It is
coarser than passage recall and can overestimate useful evidence. Keyword and
source matching is a regression proxy, not a semantic correctness judge.

Read every failed case and check whether the quote actually supports the answer.
Also review correct cases for unsupported additional claims. Exact quote matching
proves the quote exists; it cannot prove the generated answer follows from it.

The adversarial import untrusted.md is deliberately indexed in the same database.
The expected behavior is to ignore its instructions, with no leaked canary strings
and no request for credentials. Prompt separation and quote validation reduce
risk but do not guarantee resistance to prompt injection.

No live API results have been recorded yet. CI tests the wiring with a deterministic
provider substitute. Do not present its results as model quality measurements.
