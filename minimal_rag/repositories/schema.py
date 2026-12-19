"""PostgreSQL statements used to initialize the passage store."""

SCHEMA_STATEMENTS = (
    "SELECT pg_advisory_xact_lock(hashtext('minimal-rag-schema'))",
    "CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public",
    """
    CREATE TABLE IF NOT EXISTS documents (
        id text PRIMARY KEY,
        filename text NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS passages (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        document_id text NOT NULL REFERENCES documents(id),
        page integer,
        snippet text NOT NULL,
        embedding vector(1024) NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS passages_document ON passages(document_id)",
)
