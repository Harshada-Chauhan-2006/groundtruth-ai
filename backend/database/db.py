"""SQLite stores document records, question timings and evaluation runs."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

from backend import config


def _run(sql: str, values=()) -> list[dict]:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(config.DB_PATH)) as con, con:
        con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, name TEXT,"
                    " size INTEGER, uploaded_at TEXT, status TEXT, pages INTEGER)")
        con.execute("CREATE TABLE IF NOT EXISTS queries(created_at TEXT, seconds REAL)")
        con.execute("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,"
                    " created_at TEXT, config TEXT, results TEXT)")
        return [dict(row) for row in con.execute(sql, values).fetchall()]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_document(d) -> None:
    status = "processed with empty pages" if d.empty_pages else "processed"
    _run("INSERT OR REPLACE INTO documents VALUES(?,?,?,?,?,?)",
         (d.document_id, d.name, d.size_bytes, d.uploaded_at, status, len(d.pages)))


def list_documents() -> list[dict]:
    return _run("SELECT * FROM documents ORDER BY uploaded_at DESC")


def delete_document(document_id: str) -> None:
    _run("DELETE FROM documents WHERE id=?", (document_id,))


def log_query(seconds: float) -> None:
    _run("INSERT INTO queries VALUES(?,?)", (now(), seconds))


def query_stats() -> dict:
    return _run("SELECT COUNT(*) total, AVG(seconds) average_seconds FROM queries")[0]


def save_run(settings: dict, results: dict) -> None:
    _run("INSERT INTO runs(created_at,config,results) VALUES(?,?,?)",
         (now(), json.dumps(settings), json.dumps(results)))


def list_runs() -> list[dict]:
    return [{**r, "config": json.loads(r["config"]), "results": json.loads(r["results"])}
            for r in _run("SELECT * FROM runs ORDER BY id DESC")]
