"""Run from the repository root after installing the package."""

import os
from pathlib import Path

from app.models import Document
from app.provider import Provider
from app.service import Service
from app.store import Store

store = Store(os.environ["DATABASE_URL"])
store.initialize()
service = Service(store, Provider())
for path in sorted(Path("data/kb").glob("*.md")):
    count = service.ingest(Document(name=path.name, content=path.read_text(encoding="utf-8")))
    print(f"{path.name}: {count} chunks")
