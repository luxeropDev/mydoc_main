import json
import sqlite3
import threading
from pathlib import Path
from typing import Any, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS smart_visits (
    id TEXT PRIMARY KEY,
    branch_id INTEGER NOT NULL,
    appointment_id INTEGER,
    patient_id INTEGER,
    patient_name TEXT NOT NULL,
    doctor_id INTEGER,
    doctor_name TEXT,
    visit_date TEXT,
    status TEXT NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted', 'reviewed', 'confirmed')),
    raw_answers_json TEXT NOT NULL,
    brief_json TEXT NOT NULL,
    doctor_notes TEXT NOT NULL DEFAULT '',
    auto_generated_notice TEXT NOT NULL,
    synced_to_mydoc INTEGER NOT NULL DEFAULT 0 CHECK (synced_to_mydoc = 0),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_smart_visits_branch ON smart_visits(branch_id);
CREATE INDEX IF NOT EXISTS idx_smart_visits_patient ON smart_visits(patient_id);
CREATE INDEX IF NOT EXISTS idx_smart_visits_doctor ON smart_visits(doctor_id);
CREATE INDEX IF NOT EXISTS idx_smart_visits_appointment ON smart_visits(appointment_id);
CREATE INDEX IF NOT EXISTS idx_smart_visits_updated ON smart_visits(updated_at DESC);

CREATE TABLE IF NOT EXISTS local_protocols (
    id TEXT PRIMARY KEY,
    branch_id INTEGER NOT NULL,
    appointment_id INTEGER,
    smart_visit_id TEXT,
    patient_id INTEGER,
    patient_name TEXT NOT NULL,
    doctor_id INTEGER,
    doctor_name TEXT NOT NULL,
    visit_date TEXT NOT NULL,
    template_type TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'prepared', 'completed')),
    fields_json TEXT NOT NULL,
    synced_to_mydoc INTEGER NOT NULL DEFAULT 0 CHECK (synced_to_mydoc = 0),
    disclaimer TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_protocols_branch ON local_protocols(branch_id);
CREATE INDEX IF NOT EXISTS idx_protocols_patient ON local_protocols(patient_id);
CREATE INDEX IF NOT EXISTS idx_protocols_doctor ON local_protocols(doctor_id);
CREATE INDEX IF NOT EXISTS idx_protocols_updated ON local_protocols(updated_at DESC);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    token_hash TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    subject TEXT NOT NULL DEFAULT '',
    expires_at INTEGER NOT NULL,
    revoked_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_revoked_tokens_expires ON revoked_tokens(expires_at);
"""


class LocalSQLiteStore:
    """ACID-safe local SQLite storage for non-API demo features (Smart Visit & local protocol drafts).

    Always enforces synced_to_mydoc=0 at the database schema level.
    """

    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @property
    def db_path(self) -> Path:
        return self._db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self._db_path), timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_schema(self) -> None:
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("PRAGMA journal_mode=WAL;")
                with conn:
                    conn.executescript(_SCHEMA_SQL)
            finally:
                conn.close()

    # --- Smart Visits ---

    def insert_smart_visit(self, item: dict[str, Any], *, ignore_existing: bool = False) -> None:
        verb = "INSERT OR IGNORE" if ignore_existing else "INSERT"
        sql = f"""
        {verb} INTO smart_visits (
            id, branch_id, appointment_id, patient_id, patient_name,
            doctor_id, doctor_name, visit_date, status,
            raw_answers_json, brief_json, doctor_notes, auto_generated_notice,
            synced_to_mydoc, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
        """
        params = (
            item["id"],
            int(item["branch_id"]),
            item.get("appointment_id"),
            item.get("patient_id"),
            item["patient_name"],
            item.get("doctor_id"),
            item.get("doctor_name"),
            item.get("visit_date"),
            item.get("status", "submitted"),
            json.dumps(item.get("raw_answers", {}), ensure_ascii=False),
            json.dumps(item.get("brief", {}), ensure_ascii=False),
            item.get("doctor_notes", ""),
            item.get("auto_generated_notice", ""),
            item["created_at"],
            item["updated_at"],
        )
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(sql, params)
            finally:
                conn.close()

    def update_smart_visit(self, record_id: str, brief: dict[str, Any], doctor_notes: str, status: str, updated_at: str) -> bool:
        sql = """
        UPDATE smart_visits
        SET brief_json = ?, doctor_notes = ?, status = ?, updated_at = ?, synced_to_mydoc = 0
        WHERE id = ?
        """
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cur = conn.execute(
                        sql,
                        (json.dumps(brief, ensure_ascii=False), doctor_notes, status, updated_at, record_id),
                    )
                    return cur.rowcount > 0
            finally:
                conn.close()

    def delete_smart_visit(self, record_id: str) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cur = conn.execute("DELETE FROM smart_visits WHERE id = ?", (record_id,))
                    return cur.rowcount > 0
            finally:
                conn.close()

    def get_smart_visit(self, record_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM smart_visits WHERE id = ?", (record_id,)).fetchone()
                return self._row_to_smart_visit(row) if row else None
            finally:
                conn.close()

    def list_smart_visits(
        self,
        *,
        branch_id: Optional[int] = None,
        patient_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
        appointment_id: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if branch_id is not None:
            clauses.append("branch_id = ?")
            params.append(branch_id)
        if patient_id is not None:
            clauses.append("patient_id = ?")
            params.append(patient_id)
        if doctor_id is not None:
            clauses.append("doctor_id = ?")
            params.append(doctor_id)
        if appointment_id is not None:
            clauses.append("appointment_id = ?")
            params.append(appointment_id)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM smart_visits {where_sql} ORDER BY updated_at DESC"
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, params).fetchall()
                return [self._row_to_smart_visit(r) for r in rows]
            finally:
                conn.close()

    @staticmethod
    def _row_to_smart_visit(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "branch_id": row["branch_id"],
            "appointment_id": row["appointment_id"],
            "patient_id": row["patient_id"],
            "patient_name": row["patient_name"],
            "doctor_id": row["doctor_id"],
            "doctor_name": row["doctor_name"],
            "visit_date": row["visit_date"],
            "status": row["status"],
            "raw_answers": json.loads(row["raw_answers_json"]),
            "brief": json.loads(row["brief_json"]),
            "doctor_notes": row["doctor_notes"],
            "auto_generated_notice": row["auto_generated_notice"],
            "synced_to_mydoc": False,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # --- Local Protocols ---

    def insert_protocol(self, item: dict[str, Any], *, ignore_existing: bool = False) -> None:
        verb = "INSERT OR IGNORE" if ignore_existing else "INSERT"
        sql = f"""
        {verb} INTO local_protocols (
            id, branch_id, appointment_id, smart_visit_id, patient_id, patient_name,
            doctor_id, doctor_name, visit_date, template_type, status,
            fields_json, synced_to_mydoc, disclaimer, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
        """
        params = (
            item["id"],
            int(item["branch_id"]),
            item.get("appointment_id"),
            item.get("smart_visit_id"),
            item.get("patient_id"),
            item["patient_name"],
            item.get("doctor_id"),
            item["doctor_name"],
            item["visit_date"],
            item.get("template_type", "Консультативный приём"),
            item.get("status", "draft"),
            json.dumps(item.get("fields", {}), ensure_ascii=False),
            item["disclaimer"],
            item["created_at"],
            item["updated_at"],
        )
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(sql, params)
            finally:
                conn.close()

    def update_protocol(
        self,
        protocol_id: str,
        template_type: str,
        status: str,
        fields: dict[str, Any],
        disclaimer: str,
        updated_at: str,
    ) -> bool:
        sql = """
        UPDATE local_protocols
        SET template_type = ?, status = ?, fields_json = ?, disclaimer = ?, updated_at = ?, synced_to_mydoc = 0
        WHERE id = ?
        """
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cur = conn.execute(
                        sql,
                        (
                            template_type,
                            status,
                            json.dumps(fields, ensure_ascii=False),
                            disclaimer,
                            updated_at,
                            protocol_id,
                        ),
                    )
                    return cur.rowcount > 0
            finally:
                conn.close()

    def delete_protocol(self, protocol_id: str) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cur = conn.execute("DELETE FROM local_protocols WHERE id = ?", (protocol_id,))
                    return cur.rowcount > 0
            finally:
                conn.close()

    def get_protocol(self, protocol_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM local_protocols WHERE id = ?", (protocol_id,)).fetchone()
                return self._row_to_protocol(row) if row else None
            finally:
                conn.close()

    def list_protocols(
        self,
        *,
        branch_id: Optional[int] = None,
        patient_id: Optional[int] = None,
        doctor_id: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if branch_id is not None:
            clauses.append("branch_id = ?")
            params.append(branch_id)
        if patient_id is not None:
            clauses.append("patient_id = ?")
            params.append(patient_id)
        if doctor_id is not None:
            clauses.append("doctor_id = ?")
            params.append(doctor_id)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT * FROM local_protocols {where_sql} ORDER BY updated_at DESC"
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, params).fetchall()
                return [self._row_to_protocol(r) for r in rows]
            finally:
                conn.close()

    @staticmethod
    def _row_to_protocol(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "branch_id": row["branch_id"],
            "appointment_id": row["appointment_id"],
            "smart_visit_id": row["smart_visit_id"],
            "patient_id": row["patient_id"],
            "patient_name": row["patient_name"],
            "doctor_id": row["doctor_id"],
            "doctor_name": row["doctor_name"],
            "visit_date": row["visit_date"],
            "template_type": row["template_type"],
            "status": row["status"],
            "fields": json.loads(row["fields_json"]),
            "synced_to_mydoc": False,
            "disclaimer": row["disclaimer"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # --- Idempotent Legacy JSON Migration ---

    def migrate_json_records(self, json_path: Path, kind: str, validator: Any) -> tuple[int, int]:
        """Safely migrates legacy JSON records into SQLite without deleting the source JSON file.

        Returns (migrated_count, skipped_invalid_count).
        Idempotent via INSERT OR IGNORE.
        """
        if not json_path.exists():
            return 0, 0
        try:
            raw_text = json_path.read_text(encoding="utf-8")
            data = json.loads(raw_text)
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Skipping unreadable legacy JSON file", extra={"extra_data": {"path": str(json_path), "error": str(exc)}})
            return 0, 1

        if not isinstance(data, list):
            return 0, 1

        migrated = 0
        skipped = 0
        for entry in data:
            try:
                validated = validator(entry).model_dump()
                validated["synced_to_mydoc"] = False
                if kind == "smart_visit":
                    self.insert_smart_visit(validated, ignore_existing=True)
                elif kind == "protocol":
                    self.insert_protocol(validated, ignore_existing=True)
                migrated += 1
            except Exception as exc:
                skipped += 1
                logger.warning(
                    "Skipped invalid legacy JSON record during SQLite migration",
                    extra={"extra_data": {"kind": kind, "error": str(exc)}},
                )
        return migrated, skipped

    # --- Revoked Session Tokens ---

    def revoke_token(
        self,
        token_hash: str,
        *,
        role: str,
        subject: str,
        expires_at: int,
        revoked_at: int,
    ) -> None:
        sql = """
        INSERT OR REPLACE INTO revoked_tokens (token_hash, role, subject, expires_at, revoked_at)
        VALUES (?, ?, ?, ?, ?)
        """
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(sql, (token_hash, role, subject, int(expires_at), int(revoked_at)))
            finally:
                conn.close()

    def is_token_revoked(self, token_hash: str, now_ts: Optional[int] = None) -> bool:
        with self._lock:
            conn = self._connect()
            try:
                if now_ts is not None:
                    row = conn.execute(
                        "SELECT 1 FROM revoked_tokens WHERE token_hash = ? AND expires_at > ?",
                        (token_hash, int(now_ts)),
                    ).fetchone()
                else:
                    row = conn.execute(
                        "SELECT 1 FROM revoked_tokens WHERE token_hash = ?",
                        (token_hash,),
                    ).fetchone()
                return row is not None
            finally:
                conn.close()

    def purge_expired_revoked_tokens(self, now_ts: int) -> int:
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    cur = conn.execute(
                        "DELETE FROM revoked_tokens WHERE expires_at <= ?",
                        (int(now_ts),),
                    )
                    return cur.rowcount
            finally:
                conn.close()
