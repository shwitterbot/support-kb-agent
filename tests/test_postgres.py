import os
from uuid import uuid4

import psycopg
import pytest

from app.chunking import chunks
from app.models import Document, TicketRequest
from app.store import Store

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="Set TEST_DATABASE_URL for pgvector integration"
)


@pytest.fixture
def database():
    store = Store(os.environ["TEST_DATABASE_URL"])
    store.initialize()
    with store.connect() as connection:
        connection.execute("TRUNCATE documents CASCADE")
        connection.execute("TRUNCATE tickets")
    return store


def test_replace_retrieve_update_and_ticket(database, provider):
    document = Document(name="guide.md", content="Возврат платежа через оператора.")
    passages = chunks(document)
    vectors = provider.embed([c.text for c in passages])
    database.replace(document, passages, vectors)
    database.replace(document, passages, vectors)
    assert database.retrieve("Возврат платежа", vectors[0])[0].document == "guide.md"
    with database.connect() as connection:
        assert connection.execute("SELECT count(*) FROM chunks").fetchone()[0] == 1
    replacement = Document(name="guide.md", content="Оплата картой.")
    new_passages = chunks(replacement)
    database.replace(replacement, new_passages, vectors)
    assert database.document("guide.md") == "Оплата картой."
    with database.connect() as connection:
        assert connection.execute("SELECT id FROM chunks").fetchone()[0] == new_passages[0].id
    request = TicketRequest(question="Нужна помощь", request_id=uuid4())
    assert database.ticket(request) == database.ticket(request)
    assert len(database.tickets()) == 1
    with pytest.raises(ValueError):
        database.ticket(request.model_copy(update={"question": "Иной вопрос"}))


def test_embedding_failure_rolls_back_whole_replacement(database, provider):
    original = Document(name="guide.md", content="Исходный документ")
    database.replace(original, chunks(original), provider.embed(["x"]))
    modified = Document(name="guide.md", content="Изменённый документ")
    with pytest.raises(psycopg.errors.DataException):
        database.replace(modified, chunks(modified), [[1, 2]])
    assert database.document("guide.md") == original.content


def test_search_keeps_one_snapshot_during_concurrent_reimport(database, provider, monkeypatch):
    from contextlib import contextmanager

    document = Document(name="guide.md", content="Старая политика возврата")
    replacement = Document(name="guide.md", content="Новая политика возврата")
    vectors = provider.embed(["one"])
    database.replace(document, chunks(document), vectors)
    original_connect = database.connect

    class Hook:
        def __init__(self, connection):
            self.connection = connection

        def execute(self, sql, params=None):
            cursor = self.connection.execute(sql, params)
            if sql.startswith("SELECT id FROM chunks ORDER BY"):
                database.replace(replacement, chunks(replacement), vectors)
            return cursor

    @contextmanager
    def instrumented():
        with original_connect() as connection:
            yield Hook(connection)

    monkeypatch.setattr(database, "connect", instrumented)
    result = database.retrieve("политика возврата", vectors[0])
    assert result[0].text == document.content
    assert database.document("guide.md") == replacement.content
