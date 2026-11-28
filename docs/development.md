# Development and review

Feature branches group implementation, verification and fixes by actual work.
Commits retain their real timestamps. Merge commits preserve the development graph.
There is no attempt to simulate weeks of activity.

Run from the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
ruff check .
pytest -v
```

Database tests are skipped unless TEST_DATABASE_URL is supplied. They truncate
the test database tables, so use a dedicated disposable database:

```sh
docker compose up -d db
docker compose exec -T db createdb -U support support_test
TEST_DATABASE_URL=postgresql://support:support@localhost:55432/support_test pytest -v
```

GitHub Actions creates an isolated
pgvector service for each Python 3.11–3.13 job. Integration tests exercise schema
initialization, vector search, repeat imports, replacement, rollback and ticket
idempotency. API tests use provider fixtures to test contracts without paid calls.
Container CI also builds the deployable image.

The injection fixture verifies citation rejection and prompt/data separation.
Actual model behavior is tested by scripts/evaluate.py. Its results must be
reviewed manually and recorded with model name and date in eval/README.md.


## Browser verification

The UI was exercised in headless Chrome at 1280 px and 390 px widths. The checks
submitted a question, followed a source link, created a ticket, checked for
horizontal overflow and collected JavaScript errors. Backend responses for
this browser run came from a deterministic fixture. The README screenshot
shows the actual initial screen, before any model response.
