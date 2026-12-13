import json
import sqlite3
import threading
import time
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

SCHEMA_VERSION = 2

# v1 -> v2: local protocol lifecycle (draft / prepared / completed_local + sync_status=not_synced),
# template codes, AI-assisted flag; local DEMO records and in-app notifications.
_MIGRATION_V2_SQL = """
CREATE TABLE local_protocols_v2 (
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
    template_code TEXT NOT NULL DEFAULT 'consultation'
        CHECK (template_code IN ('specialist', 'ultrasound', 'consultation', 'certificate')),
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'prepared', 'completed_local')),
    sync_status TEXT NOT NULL DEFAULT 'not_synced' CHECK (sync_status = 'not_synced'),
    ai_assisted INTEGER NOT NULL DEFAULT 0 CHECK (ai_assisted IN (0, 1)),
    fields_json TEXT NOT NULL,
    synced_to_mydoc INTEGER NOT NULL DEFAULT 0 CHECK (synced_to_mydoc = 0),
    disclaimer TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
INSERT INTO local_protocols_v2 (
    id, branch_id, appointment_id, smart_visit_id, patient_id, patient_name, doctor_id, doctor_name,
    visit_date, template_type, template_code, status, sync_status, ai_assisted, fields_json,
    synced_to_mydoc, disclaimer, created_at, updated_at
)
SELECT
    id, branch_id, appointment_id, smart_visit_id, patient_id, patient_name, doctor_id, doctor_name,
    visit_date, template_type,
    CASE
        WHEN template_type LIKE '%УЗИ%' THEN 'ultrasound'
        WHEN template_type LIKE 'Справка%' THEN 'certificate'
        WHEN template_type IN ('Первичный осмотр', 'Протокол специалиста') THEN 'specialist'
        ELSE 'consultation'
    END,
    CASE status WHEN 'completed' THEN 'completed_local' ELSE status END,
    'not_synced', 0, fields_json, 0, disclaimer, created_at, updated_at
FROM local_protocols;
DROP TABLE local_protocols;
ALTER TABLE local_protocols_v2 RENAME TO local_protocols;
CREATE INDEX IF NOT EXISTS idx_protocols_branch ON local_protocols(branch_id);
CREATE INDEX IF NOT EXISTS idx_protocols_patient ON local_protocols(patient_id);
CREATE INDEX IF NOT EXISTS idx_protocols_doctor ON local_protocols(doctor_id);
CREATE INDEX IF NOT EXISTS idx_protocols_updated ON local_protocols(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_protocols_status ON local_protocols(status);

CREATE TABLE IF NOT EXISTS local_records (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('lab_result', 'document', 'media', 'payment', 'bonus')),
    branch_id INTEGER NOT NULL,
    patient_id INTEGER NOT NULL,
    appointment_id INTEGER,
    protocol_id TEXT REFERENCES local_protocols(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT '',
    record_date TEXT NOT NULL,
    amount REAL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    origin TEXT NOT NULL CHECK (origin IN ('demo_seed', 'local')),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_records_scope ON local_records(patient_id, branch_id, kind);
CREATE INDEX IF NOT EXISTS idx_records_date ON local_records(record_date DESC);

CREATE TABLE IF NOT EXISTS notifications (
    id TEXT PRIMARY KEY,
    recipient_role TEXT NOT NULL CHECK (recipient_role IN ('patient', 'doctor')),
    recipient_id TEXT NOT NULL,
    branch_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('booking_created', 'booking_cancelled', 'booking_rescheduled',
        'reminder', 'document_new', 'protocol_ready')),
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    channel_whatsapp TEXT NOT NULL DEFAULT 'not_configured'
        CHECK (channel_whatsapp IN ('not_configured', 'sent', 'failed')),
    related_id TEXT,
    is_read INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1)),
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notifications_recipient ON notifications(recipient_role, recipient_id, created_at DESC);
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
            existed = self._db_path.exists() and self._db_path.stat().st_size > 0
            conn = self._connect()
            try:
                conn.execute("PRAGMA journal_mode=WAL;")
                version = int(conn.execute("PRAGMA user_version").fetchone()[0])
                if version >= SCHEMA_VERSION:
                    return
                if existed and version < 2:
                    self._backup_before_migration(conn, version)
                with conn:
                    conn.executescript(_SCHEMA_SQL)
                # executescript() manages its own transaction; the v2 script is idempotent only as a whole,
                # so it runs inside an explicit transaction and bumps user_version atomically.
                conn.execute("PRAGMA foreign_keys=OFF;")
                conn.executescript("BEGIN;\n" + _MIGRATION_V2_SQL + f"\nPRAGMA user_version={SCHEMA_VERSION};\nCOMMIT;")
                conn.execute("PRAGMA foreign_keys=ON;")
                logger.info("SQLite schema migrated", extra={"extra_data": {"from": version, "to": SCHEMA_VERSION}})
            finally:
                conn.close()
        self._restrict_permissions()

    def _backup_before_migration(self, conn: sqlite3.Connection, version: int) -> None:
        """Consistent copy of the DB (incl. WAL) before a schema change. Never deletes anything."""
        target = self._db_path.with_name(f"{self._db_path.name}.pre-v{SCHEMA_VERSION}-{int(time.time())}.bak")
        backup_conn = sqlite3.connect(str(target))
        try:
            conn.backup(backup_conn)
        finally:
            backup_conn.close()
        try:
            target.chmod(0o600)
        except OSError:
            pass
        logger.info("SQLite backup created before migration", extra={"extra_data": {"from_version": version}})

    def _restrict_permissions(self) -> None:
        # Local medical demo data: owner read/write only.
        for suffix in ("", "-wal", "-shm"):
            path = Path(str(self._db_path) + suffix)
            try:
                if path.exists():
                    path.chmod(0o600)
            except OSError:
                pass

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
            doctor_id, doctor_name, visit_date, template_type, template_code, status,
            sync_status, ai_assisted, fields_json, synced_to_mydoc, disclaimer, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'not_synced', ?, ?, 0, ?, ?, ?)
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
            item.get("template_code", "consultation"),
            "completed_local" if item.get("status") == "completed" else item.get("status", "draft"),
            1 if item.get("ai_assisted") else 0,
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
        template_code: str = "consultation",
        ai_assisted: bool = False,
    ) -> bool:
        sql = """
        UPDATE local_protocols
        SET template_type = ?, template_code = ?, status = ?, ai_assisted = ?, fields_json = ?, disclaimer = ?,
            updated_at = ?, synced_to_mydoc = 0, sync_status = 'not_synced'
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
                            template_code,
                            status,
                            1 if ai_assisted else 0,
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
        status: Optional[str] = None,
        template_code: Optional[str] = None,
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
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if template_code is not None:
            clauses.append("template_code = ?")
            params.append(template_code)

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
            "template_code": row["template_code"],
            "status": row["status"],
            "sync_status": row["sync_status"],
            "ai_assisted": bool(row["ai_assisted"]),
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

    # --- Local DEMO records (lab results, documents, media, demo payments, bonuses) ---

    def insert_record(self, item: dict[str, Any], *, ignore_existing: bool = False) -> None:
        verb = "INSERT OR IGNORE" if ignore_existing else "INSERT"
        sql = f"""
        {verb} INTO local_records (
            id, kind, branch_id, patient_id, appointment_id, protocol_id, title, category, status,
            record_date, amount, payload_json, origin, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            item["id"],
            item["kind"],
            int(item["branch_id"]),
            int(item["patient_id"]),
            item.get("appointment_id"),
            item.get("protocol_id"),
            item["title"],
            item.get("category", ""),
            item.get("status", ""),
            item["record_date"],
            item.get("amount"),
            json.dumps(item.get("payload", {}), ensure_ascii=False),
            item["origin"],
            item["created_at"],
        )
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(sql, params)
            finally:
                conn.close()

    def list_records(self, *, kind: str, patient_id: int, branch_id: int) -> list[dict[str, Any]]:
        sql = """
        SELECT * FROM local_records WHERE kind = ? AND patient_id = ? AND branch_id = ?
        ORDER BY record_date DESC, id
        """
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, (kind, int(patient_id), int(branch_id))).fetchall()
                return [self._row_to_record(r) for r in rows]
            finally:
                conn.close()

    def get_record(self, record_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM local_records WHERE id = ?", (record_id,)).fetchone()
                return self._row_to_record(row) if row else None
            finally:
                conn.close()

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "kind": row["kind"],
            "branch_id": row["branch_id"],
            "patient_id": row["patient_id"],
            "appointment_id": row["appointment_id"],
            "protocol_id": row["protocol_id"],
            "title": row["title"],
            "category": row["category"],
            "status": row["status"],
            "record_date": row["record_date"],
            "amount": row["amount"],
            "payload": json.loads(row["payload_json"] or "{}"),
            "origin": row["origin"],
            "created_at": row["created_at"],
        }

    # --- In-app notifications ---

    def insert_notification(self, item: dict[str, Any]) -> None:
        sql = """
        INSERT OR IGNORE INTO notifications (
            id, recipient_role, recipient_id, branch_id, kind, title, body, channel_whatsapp,
            related_id, is_read, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
        """
        params = (
            item["id"],
            item["recipient_role"],
            str(item["recipient_id"]),
            int(item["branch_id"]),
            item["kind"],
            item["title"],
            item["body"],
            item.get("channel_whatsapp", "not_configured"),
            item.get("related_id"),
            item["created_at"],
        )
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    conn.execute(sql, params)
            finally:
                conn.close()

    def list_notifications(self, *, recipient_role: str, recipient_id: str, limit: int = 100) -> list[dict[str, Any]]:
        sql = """
        SELECT * FROM notifications WHERE recipient_role = ? AND recipient_id = ?
        ORDER BY created_at DESC, id DESC LIMIT ?
        """
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(sql, (recipient_role, str(recipient_id), int(limit))).fetchall()
                return [
                    {
                        "id": r["id"],
                        "branch_id": r["branch_id"],
                        "kind": r["kind"],
                        "title": r["title"],
                        "body": r["body"],
                        "channel_whatsapp": r["channel_whatsapp"],
                        "related_id": r["related_id"],
                        "is_read": bool(r["is_read"]),
                        "created_at": r["created_at"],
                    }
                    for r in rows
                ]
            finally:
                conn.close()

    def mark_notifications_read(self, *, recipient_role: str, recipient_id: str, ids: Optional[list[str]] = None) -> int:
        sql = "UPDATE notifications SET is_read = 1 WHERE recipient_role = ? AND recipient_id = ?"
        params: list[Any] = [recipient_role, str(recipient_id)]
        if ids:
            sql += f" AND id IN ({','.join('?' for _ in ids)})"
            params.extend(ids)
        with self._lock:
            conn = self._connect()
            try:
                with conn:
                    return conn.execute(sql, params).rowcount
            finally:
                conn.close()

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
