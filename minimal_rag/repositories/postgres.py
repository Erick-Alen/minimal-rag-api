import json

import psycopg
from psycopg.rows import DictRow, dict_row

from minimal_rag.application.models import IndexedDocument, SearchHit
from minimal_rag.repositories.schema import SCHEMA_STATEMENTS

DEFAULT_DATABASE_URL = "postgresql://rag:rag@127.0.0.1:15432/rag"


class PostgresPassageRepository:
    def __init__(self, database_url: str):
        self.database_url = database_url
        with self._connect() as db:
            for statement in SCHEMA_STATEMENTS:
                db.execute(statement)

    def get_document(self, document_id: str) -> IndexedDocument | None:
        with self._connect() as db:
            return self._indexed_document(db, document_id)

    def save_document(
        self,
        document_id: str,
        filename: str,
        passages: list[tuple[int | None, str]],
        embeddings: list[list[float]],
    ) -> IndexedDocument:
        with self._connect() as db:
            inserted = db.execute(
                """
                INSERT INTO documents (id, filename) VALUES (%s, %s)
                ON CONFLICT (id) DO NOTHING RETURNING id
                """,
                (document_id, filename),
            ).fetchone()
            if inserted is not None:
                with db.cursor() as cursor:
                    cursor.executemany(
                        """
                        INSERT INTO passages (document_id, page, snippet, embedding)
                        VALUES (%s, %s, %s, %s::vector)
                        """,
                        (
                            (document_id, page, snippet, json.dumps(embedding))
                            for (page, snippet), embedding in zip(passages, embeddings, strict=True)
                        ),
                    )
            indexed = self._indexed_document(db, document_id)
            assert indexed is not None
            return indexed

    def has_passages(self, document_id: str | None) -> bool:
        with self._connect() as db:
            return (
                db.execute(
                    "SELECT 1 FROM passages WHERE (%s::text IS NULL OR document_id = %s) LIMIT 1",
                    (document_id, document_id),
                ).fetchone()
                is not None
            )

    def find_nearest(
        self, query_vector: list[float], limit: int, document_id: str | None
    ) -> list[SearchHit]:
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT p.id AS passage_id, p.document_id, d.filename, p.page, p.snippet,
                       1 - (p.embedding <=> %s::vector) AS score
                FROM passages p JOIN documents d ON p.document_id = d.id
                WHERE (%s::text IS NULL OR p.document_id = %s)
                ORDER BY score DESC, p.id
                LIMIT %s
                """,
                (json.dumps(query_vector), document_id, document_id, limit),
            ).fetchall()
        return [SearchHit.model_validate(row) for row in rows]

    def _connect(self) -> psycopg.Connection[DictRow]:
        return psycopg.Connection[DictRow].connect(
            self.database_url, row_factory=dict_row, connect_timeout=5
        )

    @staticmethod
    def _indexed_document(
        db: psycopg.Connection[DictRow], document_id: str
    ) -> IndexedDocument | None:
        row = db.execute(
            """
            SELECT d.id AS document_id, d.filename, count(p.id) AS passages
            FROM documents d JOIN passages p ON p.document_id = d.id
            WHERE d.id = %s GROUP BY d.id
            """,
            (document_id,),
        ).fetchone()
        return IndexedDocument.model_validate(row) if row is not None else None
