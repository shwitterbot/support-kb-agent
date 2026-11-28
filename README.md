# LumenCloud Support · RAG assistant

[![CI](https://github.com/shwitterbot/support-kb-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/shwitterbot/support-kb-agent/actions/workflows/ci.yml)

A support assistant for a fictional SaaS company. Ask in Russian, get an answer
with evidence quotes and document links, clarify an ambiguous request, or create
a persistent operator ticket.

**FastAPI · PostgreSQL 16 + pgvector · OpenAI · plain browser UI**

## Run locally

Requires Docker Compose and an OpenAI API key with API billing enabled.
The application uses gpt-5-mini for answers and text-embedding-3-small for retrieval.

```bash
git clone https://github.com/shwitterbot/support-kb-agent.git
cd support-kb-agent
cp .env.example .env
# Set OPENAI_API_KEY and a random ADMIN_TOKEN in .env.
docker compose up --build -d
docker compose exec api python -c "from app.main import app; print(app.title)"
```

Open [the support UI](http://localhost:8000). Expand “Управление базой знаний” to
upload the four Markdown files from data/kb using ADMIN_TOKEN. Include untrusted.md
to test the malicious import. Or install the Python package locally and batch load:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
set -a
source .env
set +a
python scripts/ingest.py
```

Try “Как сбросить пароль?”, “Не работает, помогите разобраться.” and
“Есть ли интеграция с SAP?”. Follow-up information can be entered in the context
field. When the assistant suggests an operator, press “Создать заявку оператору”.
View the queue with GET /api/tickets and Authorization: Bearer ADMIN_TOKEN.
Interactive API documentation is available at [localhost:8000/docs](http://localhost:8000/docs).

## Architecture

```mermaid
flowchart LR
  D["Markdown upload"] --> E["Embed chunks"] --> PG[("PostgreSQL + pgvector")]
  Q["Question + context"] --> R["Dense + Russian lexical retrieval"]
  PG --> R --> M["Structured model decision"]
  M --> V["Citation validation"]
  V --> A["Answer + source links"]
  V --> C["Clarify or offer handoff"]
  C --> U["User confirms"] --> T[("Operator queue")]
```

Imports replace documents atomically. Source links include original line ranges.
The application rejects invented source IDs and quotes absent from the retrieved
passage. The UI renders model and document content as text.

[Design decisions and trust boundaries](docs/architecture.md)

## Quality and evaluation

The [45 labeled scenarios](eval/questions.jsonl) include reference answers,
expected routes and source documents. They cover policy questions, account actions,
unknown topics, ambiguous requests and prompt injection.

```bash
python scripts/evaluate.py
```

This produces reports/live.json with dense vs hybrid document recall@5, route
accuracy, keyword/source regression checks, per-question answers and latency.
Read failures alongside their evidence to identify retrieval and generation errors.

Live OpenAI metrics are pending because development ran without an API key.
CI verifies backend behavior with a deterministic model fixture and actual
PostgreSQL/pgvector. Those tests measure implementation correctness.
[Evaluation protocol and limits](eval/README.md)

## Tests

```bash
ruff check .
pytest -v
```

Set TEST_DATABASE_URL to a dedicated database to include destructive integration
tests. CI runs the full suite against an isolated pgvector service on Python
3.11–3.13 and builds the Docker image. Test reports are uploaded as CI artifacts.

[Local integration setup and development history](docs/development.md)

## Current limits

The dataset is small and hand-authored. Quoted evidence can be irrelevant, and
citation validation does not establish entailment of every generated claim.
No live quality improvement is claimed until the evaluation has run.
Tickets are stored for an operator to read through the API. External helpdesk
notifications and customer authentication would require additional implementation.
Use this loopback demo with fictional data.
