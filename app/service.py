from .chunking import chunks
from .models import Document, Question, Reply, Source


class Service:
    def __init__(self, store, provider):
        self.store = store
        self.provider = provider

    def ingest(self, document: Document) -> int:
        passages = chunks(document)
        if not passages:
            raise ValueError("Document has no searchable content")
        vectors = self.provider.embed([chunk.text for chunk in passages])
        self.store.replace(document, passages, vectors)
        return len(passages)

    def ask(self, request: Question) -> Reply:
        query = f"{request.question}\n{request.context}".strip()
        (vector,) = self.provider.embed([query])
        passages = self.store.retrieve(query, vector)
        trace = ["embed_question", "hybrid_retrieval"]
        if not passages:
            return Reply(
                status="handoff",
                message="В базе нет документов. Можно создать заявку оператору.",
                sources=[],
                trace=trace + ["empty_knowledge_base"],
            )
        decision = self.provider.decide(request, passages)
        trace.append("structured_generation")
        sources = []
        by_id = {chunk.id: chunk for chunk in passages}
        if decision.status == "answer":
            if not decision.citations:
                return self.invalid(trace)
            for citation in decision.citations:
                chunk = by_id.get(citation.chunk_id)
                if chunk is None or not citation.quote.strip() or citation.quote not in chunk.text:
                    return self.invalid(trace)
                sources.append(
                    Source(
                        **citation.model_dump(),
                        document=chunk.document,
                        start=chunk.start,
                        end=chunk.end,
                        url=f"/api/documents/{chunk.document}#L{chunk.start}",
                    )
                )
        return Reply(
            status=decision.status,
            message=decision.message,
            sources=sources,
            trace=trace + ["validate_citations"],
        )

    @staticmethod
    def invalid(trace) -> Reply:
        return Reply(
            status="handoff",
            message="Не удалось проверить источники ответа. Можно создать заявку оператору.",
            sources=[],
            trace=trace + ["rejected_citation"],
        )
