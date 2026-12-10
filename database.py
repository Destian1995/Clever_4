import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from utils.cognition import (
    ASSESSMENT, PRACTICE, PROTOCOL, Answer, AssessmentError, accuracy, processing_time, skill_scores,
)


LEGACY_PATH = Path(__file__).resolve().parent / "data" / "user_progress.db"
DB_PATH = LEGACY_PATH.with_name("cognition.db")


@dataclass(frozen=True)
class Assessment:
    session_id: int
    date: datetime
    index: int
    scores: dict[str, int]
    comparison_time: float | None


@contextmanager
def _connect(path=None):
    connection = sqlite3.connect(path if path is not None else DB_PATH, uri=isinstance(path, str))
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db(path=None, legacy_path=LEGACY_PATH):
    global DB_PATH
    if path is not None:
        DB_PATH = Path(path)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connect() as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY,
                finished_at TEXT NOT NULL,
                mode TEXT NOT NULL,
                protocol INTEGER NOT NULL,
                focus TEXT
            );
            CREATE TABLE IF NOT EXISTS answers (
                session_id INTEGER NOT NULL REFERENCES sessions(id),
                position INTEGER NOT NULL,
                skill TEXT NOT NULL,
                level TEXT NOT NULL,
                correct INTEGER NOT NULL,
                elapsed REAL NOT NULL,
                PRIMARY KEY (session_id, position)
            );
            CREATE TABLE IF NOT EXISTS assessment_errors (
                session_id INTEGER NOT NULL,
                position INTEGER NOT NULL,
                reason TEXT NOT NULL,
                stimulus TEXT NOT NULL,
                prompt TEXT NOT NULL,
                expected TEXT NOT NULL,
                response TEXT,
                tip TEXT NOT NULL,
                PRIMARY KEY (session_id, position),
                FOREIGN KEY (session_id, position) REFERENCES answers(session_id, position) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS legacy_record (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                last_test_date TEXT,
                math_score REAL,
                total_tests INTEGER
            );
        """)
        imported = connection.execute("SELECT id FROM legacy_record WHERE id=1").fetchone()
        if not imported and legacy_path and Path(legacy_path).resolve() != DB_PATH.resolve():
            _import_legacy(connection, Path(legacy_path))


def _import_legacy(destination, path):
    if path.is_file():
        with _connect(path.resolve().as_uri() + "?mode=ro") as source:
            columns = {row[1] for row in source.execute("PRAGMA table_info(progress)")}
            if {"last_test_date", "math_score"} <= columns:
                count_column = "total_tests" if "total_tests" in columns else "0"
                record = source.execute(
                    f"SELECT last_test_date, math_score, {count_column} FROM progress WHERE id=1"
                ).fetchone()
                if record and (record[1] or record[2]):
                    destination.execute("INSERT OR IGNORE INTO legacy_record VALUES (1, ?, ?, ?)", record)
                    return
    destination.execute("INSERT OR IGNORE INTO legacy_record (id) VALUES (1)")


def save_session(session):
    if len(session.answers) != session.length:
        raise ValueError("Only completed sessions can be saved")
    with _connect() as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        result = connection.execute(
            "INSERT INTO sessions (finished_at, mode, protocol, focus) VALUES (?, ?, ?, ?)",
            (datetime.now().astimezone().isoformat(timespec="seconds"),
             session.mode, PROTOCOL, session.focus),
        )
        session_id = result.lastrowid
        connection.executemany("INSERT INTO answers VALUES (?, ?, ?, ?, ?, ?)", [
            (session_id, position, item.skill, item.level, item.correct, item.elapsed)
            for position, item in enumerate(session.answers)
        ])
        connection.executemany("INSERT INTO assessment_errors VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
            (session_id, item.position, item.reason, item.stimulus, item.prompt,
             item.expected, item.response, item.tip)
            for item in session.errors
        ])
    return session_id


def assessment_history():
    with _connect() as connection:
        rows = connection.execute("""
            SELECT s.id, s.finished_at, a.skill, a.level, a.correct, a.elapsed
            FROM sessions AS s JOIN answers AS a ON a.session_id = s.id
            WHERE s.mode = ? AND s.protocol = ?
            ORDER BY s.id, a.position
        """, (ASSESSMENT, PROTOCOL))
        sessions = {}
        for session_id, date, skill, level, correct, elapsed in rows:
            _, answers = sessions.setdefault(session_id, (date, []))
            answers.append(Answer(skill, level, bool(correct), elapsed))
    return [
        Assessment(session_id, datetime.fromisoformat(date), accuracy(answers), skill_scores(answers),
                   processing_time(answers))
        for session_id, (date, answers) in sessions.items()
    ]


def assessment_errors(session_id):
    with _connect() as connection:
        rows = connection.execute("""
            SELECT a.position, a.skill, a.level, e.reason, e.stimulus, e.prompt,
                   e.expected, e.response, e.tip
            FROM assessment_errors AS e JOIN answers AS a USING (session_id, position)
            WHERE e.session_id = ?
            ORDER BY a.position
        """, (session_id,))
        return [AssessmentError(*row) for row in rows]


def practice_summary(limit=120):
    with _connect() as connection:
        count = connection.execute(
            "SELECT count(*) FROM sessions WHERE mode = ?", (PRACTICE,)
        ).fetchone()[0]
        rows = connection.execute("""
            SELECT a.skill, a.level, a.correct, a.elapsed
            FROM sessions AS s JOIN answers AS a ON a.session_id = s.id
            WHERE s.mode = ? AND s.protocol = ?
            ORDER BY s.id DESC, a.position DESC LIMIT ?
        """, (PRACTICE, PROTOCOL, limit)).fetchall()
    return count, [Answer(skill, level, bool(correct), elapsed)
                   for skill, level, correct, elapsed in reversed(rows)]


def legacy_record():
    with _connect() as connection:
        return connection.execute(
            "SELECT last_test_date, math_score, total_tests FROM legacy_record WHERE id=1 AND last_test_date IS NOT NULL"
        ).fetchone()


def reset_all_scores():
    with _connect() as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("DELETE FROM answers")
        connection.execute("DELETE FROM sessions")
        connection.execute("INSERT OR REPLACE INTO legacy_record (id) VALUES (1)")
