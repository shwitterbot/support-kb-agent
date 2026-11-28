import hmac
import os
from contextlib import asynccontextmanager
from importlib.resources import files

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from openai import OpenAIError

from .models import Document, Question, Reply, TicketRequest
from .provider import Provider
from .service import Service
from .store import Store


def create_app(service=None, admin_token=None):
    @asynccontextmanager
    async def lifespan(app):
        if service is None:
            store = Store(os.environ["DATABASE_URL"])
            store.initialize()
            app.state.service = Service(store, Provider())
        yield

    app = FastAPI(title="LumenCloud Support", version="0.1.0", lifespan=lifespan)
    app.state.service = service
    token = admin_token if admin_token is not None else os.getenv("ADMIN_TOKEN", "")

    def admin(authorization: str = Header(default="")):
        if not token or not hmac.compare_digest(authorization, f"Bearer {token}"):
            raise HTTPException(401, "Admin token required")

    def backend():
        return app.state.service

    @app.exception_handler(OpenAIError)
    @app.exception_handler(psycopg.Error)
    def unavailable(request, error):
        return JSONResponse(status_code=503, content={"detail": "Backend unavailable. Please retry."})

    @app.get("/", response_class=HTMLResponse)
    def home():
        return files("app").joinpath("index.html").read_text()

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/documents", dependencies=[Depends(admin)])
    def ingest(document: Document, support=Depends(backend)):
        try:
            return {"chunks": support.ingest(document)}
        except ValueError as error:
            raise HTTPException(422, "Document could not be indexed") from error

    @app.get("/api/documents/{name}", response_class=HTMLResponse)
    def source(name: str, support=Depends(backend)):
        import html

        content = support.store.document(name)
        if content is None:
            raise HTTPException(404, "Document not found")
        lines = "\n".join(
            f'<div id="L{i}">{i:4} {html.escape(line)}</div>'
            for i, line in enumerate(content.splitlines(), 1)
        )
        return f'<meta charset="utf-8"><title>{html.escape(name)}</title><pre>{lines}</pre>'

    @app.post("/api/ask", response_model=Reply)
    def ask(question: Question, support=Depends(backend)):
        try:
            return support.ask(question)
        except ValueError:
            raise HTTPException(502, "Model output could not be validated") from None

    @app.post("/api/tickets", status_code=201)
    def ticket(request: TicketRequest, support=Depends(backend)):
        try:
            return {"id": support.store.ticket(request), "status": "queued"}
        except ValueError as error:
            raise HTTPException(409, str(error)) from error

    @app.get("/api/tickets", dependencies=[Depends(admin)])
    def tickets(support=Depends(backend)):
        return support.store.tickets()

    return app


app = create_app()
