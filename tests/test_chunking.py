from app.chunking import chunks
from app.models import Document


def test_lines_and_stable_ids():
    document = Document(name="guide.md", content="# Guide\n\nFirst paragraph.\nContinued.\n\nLast.")
    passages = chunks(document)
    assert [(c.start, c.end) for c in passages] == [(1, 1), (3, 4), (6, 6)]
    assert passages == chunks(document)


def test_long_line_is_bounded_without_data_loss():
    document = Document(name="long.md", content="a" * 2500)
    passages = chunks(document)
    assert all(len(c.text) <= 1200 for c in passages)
    assert "".join(c.text for c in passages) == document.content
