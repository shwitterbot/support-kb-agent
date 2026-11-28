from uuid import uuid4

import pytest

from app.models import Citation, Decision


class FakeProvider:
    """Contract fixture. Never used to claim model answer quality."""

    def __init__(self):
        self.decision = None
        self.payload = None

    def embed(self, texts):
        # Deterministic vectors for DB plumbing; no semantic meaning.
        return [[1.0, *([0.0] * 1535)] for text in texts]

    def decide(self, request, passages):
        self.payload = (request, passages)
        return self.decision or Decision(
            status="answer",
            message=passages[0].text,
            citations=[Citation(chunk_id=passages[0].id, quote=passages[0].text)],
        )


class MemoryStore:
    def __init__(self):
        self.passages = []
        self.documents = {}
        self.queue = {}

    def replace(self, document, passages, vectors):
        self.documents[document.name] = document.content
        self.passages = passages

    def retrieve(self, question, vector):
        return self.passages

    def document(self, name):
        return self.documents.get(name)

    def ticket(self, request):
        identity = str(request.request_id)
        if identity in self.queue and self.queue[identity] != request:
            raise ValueError("Request ID already belongs to a different ticket")
        self.queue[identity] = request
        return identity

    def tickets(self):
        return [{"id": uuid4(), "question": item.question} for item in self.queue.values()]


@pytest.fixture
def provider():
    return FakeProvider()


@pytest.fixture
def store():
    return MemoryStore()
