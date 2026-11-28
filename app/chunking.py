import hashlib

from .models import Chunk, Document


def chunks(document: Document, limit: int = 1200) -> list[Chunk]:
    """Keep original line ranges and bounded passages, including long single lines."""
    result = []
    lines = document.content.splitlines()
    pending = []
    start = 1

    def emit(end: int):
        if pending:
            text = "\n".join(pending)
            identity = f"{document.name}:{start}:{end}:{text}"
            result.append(
                Chunk(
                    id=hashlib.sha256(identity.encode()).hexdigest()[:24],
                    document=document.name,
                    text=text,
                    start=start,
                    end=end,
                )
            )

    for number, line in enumerate(lines, 1):
        if not line.strip():
            emit(number - 1)
            pending = []
            start = number + 1
            continue
        if pending and sum(map(len, pending)) + len(pending) + len(line) > limit:
            emit(number - 1)
            pending = []
            start = number
        for offset in range(0, max(len(line), 1), limit):
            fragment = line[offset : offset + limit]
            if offset:
                emit(number)
                pending = []
                start = number
            pending.append(fragment)
    emit(len(lines))
    return result
