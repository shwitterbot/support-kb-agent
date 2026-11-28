CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS documents (
    name text PRIMARY KEY,
    content text NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS chunks (
    id text PRIMARY KEY,
    document text NOT NULL REFERENCES documents(name) ON DELETE CASCADE,
    text text NOT NULL,
    start_line integer NOT NULL,
    end_line integer NOT NULL,
    embedding vector(1536) NOT NULL,
    search tsvector GENERATED ALWAYS AS (to_tsvector('russian', text)) STORED
);
CREATE INDEX IF NOT EXISTS chunks_search ON chunks USING gin(search);
CREATE TABLE IF NOT EXISTS tickets (
    id uuid PRIMARY KEY,
    question text NOT NULL,
    context text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
