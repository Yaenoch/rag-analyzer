import sqlite3
from typing import Optional


class ManifestStore:
    """SQLite manifest tracking ingested file paths and their SHA-256 hashes."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS file_manifest (
                    file_path TEXT PRIMARY KEY,
                    sha256_hash TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def get_hash(self, file_path: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT sha256_hash FROM file_manifest WHERE file_path = ?",
                (file_path,),
            ).fetchone()
            return row[0] if row else None

    def upsert_hash(self, file_path: str, sha256_hash: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO file_manifest (file_path, sha256_hash, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(file_path) DO UPDATE SET
                    sha256_hash = excluded.sha256_hash,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (file_path, sha256_hash),
            )
            conn.commit()

    def delete_entry(self, file_path: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM file_manifest WHERE file_path = ?",
                (file_path,),
            )
            conn.commit()
