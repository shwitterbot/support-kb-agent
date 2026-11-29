# Design and tradeoffs

## Request path

1. Embed the question with text-embedding-3-small (1536 dimensions).
2. Retrieve up to 20 dense candidates and 20 Russian full-text matches.
3. Fuse the ranks with reciprocal rank fusion, k=60, keep five passages.
4. Ask one chat model for a structured answer/clarification/handoff decision.
5. Check every returned quote against its retrieved chunk and create internal source links.
6. Create a durable ticket only when the user presses the handoff button.

There is one generation call per question. Embeddings use a dedicated model.
Context from the previous request is an explicit field, not a hidden server session.
A retry of a ticket request with the same UUID and same body returns the same ticket.
Reusing the UUID for different content returns 409. Tickets are a local queue, with
an authenticated listing API. No notification is delivered to an external helpdesk.

## Storage and ingestion

Markdown uploads are validated JSON with a safe filename and bounded text length.
Embeddings are computed before opening the replace transaction. A per-document
advisory transaction lock serializes concurrent imports. A failed vector insert
rolls back the document and all chunk changes together. Repeat imports replace
the previous chunk set. Retrieval uses a repeatable-read snapshot so candidate
IDs and fetched passages stay consistent during a concurrent reimport. Do not change embedding models without reindexing.

For this small KB the vector search is exact. An approximate HNSW index would need
a measured corpus size and latency requirement before adding recall tradeoffs.
Russian full-text matches improve exact product-term retrieval; the evaluation
script compares hybrid and dense-only search on the same embeddings.

## Trust boundaries

Documents never enter the system instruction. They are serialized with the user
request in a separate data message. Model-supplied source IDs and quotes are checked
against retrieved passages. UI output uses textContent and source views HTML-escape
document content. Links are constructed by the application from validated names.

A valid quote may still be irrelevant, and a model may add unsupported claims
alongside a correct citation. Injection defenses require live adversarial testing.
The included malicious document is part of the live evaluation corpus.

Admin uploads and the operator queue require a bearer token. The local UI keeps
that token only in memory. Public endpoints are intended for a loopback demo with
fictional, public KB content. A hosted deployment needs user authentication,
rate limits, TLS and retention policy before handling customer data. The source
endpoint exposes full KB documents. Do not load confidential documents into a
public deployment.

## Failure handling

Provider and database errors yield 503. Invalid model structures yield 502.
Bad or missing citations yield a handoff suggestion. Neither an infrastructure
failure nor a handoff suggestion creates a ticket automatically. The health route
is a liveness check. It does not validate DB or provider readiness.

Source URLs show the latest document revision. Reimporting a document can move
its lines, so previously displayed links should be rechecked after an update.
