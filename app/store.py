from importlib.resources import files

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector

from .models import Chunk, Document, TicketRequest


class Store:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def initialize(self):
        with psycopg.connect(self.dsn) as connection:
            connection.execute(files("app").joinpath("schema.sql").read_text())

    def connect(self):
        connection = psycopg.connect(self.dsn, connect_timeout=5)
        try:
            register_vector(connection)
            connection.execute("SET statement_timeout = '10s'")
            connection.commit()
        except Exception:
            connection.close()
            raise
        return connection

    def replace(self, document: Document, passages: list[Chunk], vectors: list[list[float]]):
        if len(passages) != len(vectors):
            raise ValueError("Embedding count differs from chunk count")
        with self.connect() as connection:
            # Serialize concurrent updates of the same document within this transaction.
            connection.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (document.name,))
            connection.execute(
                """
                INSERT INTO documents(name, content) VALUES (%s, %s)
                ON CONFLICT(name) DO UPDATE SET content=excluded.content, updated_at=now()
            """,
                (document.name, document.content),
            )
            connection.execute("DELETE FROM chunks WHERE document=%s", (document.name,))
            for passage, vector in zip(passages, vectors, strict=True):
                connection.execute(
                    """
                    INSERT INTO chunks(id,document,text,start_line,end_line,embedding)
                    VALUES (%s,%s,%s,%s,%s,%s)
                """,
                    (passage.id, passage.document, passage.text, passage.start, passage.end, Vector(vector)),
                )

    def retrieve(self, question: str, vector: list[float], mode: str = "hybrid") -> list[Chunk]:
        with self.connect() as connection:
            # Keep candidate IDs and fetched passages in one snapshot during reimports.
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            dense = connection.execute(
                "SELECT id FROM chunks ORDER BY embedding <=> %s LIMIT 20", (Vector(vector),)
            ).fetchall()
            lexical = (
                connection.execute(
                    """
                SELECT id FROM chunks WHERE search @@ plainto_tsquery('russian', %s)
                ORDER BY ts_rank_cd(search, plainto_tsquery('russian', %s)) DESC, id LIMIT 20
            """,
                    (question, question),
                ).fetchall()
                if mode == "hybrid"
                else []
            )
            scores = {}
            for ranking in (dense, lexical):
                for rank, (identity,) in enumerate(ranking, 1):
                    scores[identity] = scores.get(identity, 0) + 1 / (60 + rank)
            selected = sorted(scores, key=lambda key: (-scores[key], key))[:5]
            if not selected:
                return []
            rows = connection.execute(
                "SELECT id, document, text, start_line, end_line FROM chunks WHERE id = ANY(%s)",
                (selected,),
            ).fetchall()
            by_id = {
                row[0]: Chunk(id=row[0], document=row[1], text=row[2], start=row[3], end=row[4])
                for row in rows
            }
            return [by_id[identity] for identity in selected]

    def document(self, name: str) -> str | None:
        with self.connect() as connection:
            row = connection.execute("SELECT content FROM documents WHERE name=%s", (name,)).fetchone()
            return row[0] if row else None

    def ticket(self, request: TicketRequest) -> str:
        with self.connect() as connection:
            row = connection.execute(
                """
                INSERT INTO tickets(id,question,context) VALUES (%s,%s,%s)
                ON CONFLICT(id) DO UPDATE SET id=tickets.id
                RETURNING id,question,context
            """,
                (request.request_id, request.question, request.context),
            ).fetchone()
            if row[1:] != (request.question, request.context):
                raise ValueError("Request ID already belongs to a different ticket")
            return str(row[0])

    def tickets(self) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id,question,context,created_at FROM tickets ORDER BY created_at DESC LIMIT 100"
            ).fetchall()
            return [dict(zip(("id", "question", "context", "created_at"), row, strict=True)) for row in rows]
