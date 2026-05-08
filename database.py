import sqlite3
from datetime import datetime, timedelta

DB_PATH = 'data/user_progress.db'


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY,
            last_test_date TEXT,
            attention_score REAL DEFAULT 0,
            logic_score REAL DEFAULT 0,
            processing_score REAL DEFAULT 0,
            math_score REAL DEFAULT 0,
            memory_score REAL DEFAULT 0,
            iq_score REAL DEFAULT 0,
            total_tests INTEGER DEFAULT 0
        )
    ''')
    # Migration: add missing columns to existing DBs
    for col, col_def in [
        ('iq_score', 'REAL DEFAULT 0'),
        ('total_tests', 'INTEGER DEFAULT 0'),
    ]:
        try:
            cursor.execute(f'ALTER TABLE progress ADD COLUMN {col} {col_def}')
        except Exception:
            pass  # column already exists
    cursor.execute('INSERT OR IGNORE INTO progress (id, last_test_date) VALUES (1, date("now"))')
    conn.commit()
    conn.close()


def save_scores(answers_log, iq):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    scores = {
        'внимание': 0,
        'логика': 0,
        'обработка информации': 0,
        'счет в уме': 0,
        'память': 0,
    }

    for entry in answers_log:
        cat = entry['category']
        if entry['is_correct'] and cat in scores:
            scores[cat] += entry.get('points', 0)

    cursor.execute('''
        UPDATE progress SET
            attention_score    = ?,
            logic_score        = ?,
            processing_score   = ?,
            math_score         = ?,
            memory_score       = ?,
            iq_score           = ?,
            total_tests        = total_tests + 1,
            last_test_date     = date("now")
        WHERE id = 1
    ''', (
        scores['внимание'],
        scores['логика'],
        scores['обработка информации'],
        scores['счет в уме'],
        scores['память'],
        iq,
    ))
    conn.commit()
    conn.close()


def get_progress():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM progress WHERE id=1')
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            'id': row[0],
            'last_test_date': row[1],
            'attention_score': row[2] or 0,
            'logic_score': row[3] or 0,
            'processing_score': row[4] or 0,
            'math_score': row[5] or 0,
            'memory_score': row[6] or 0,
            'iq_score': row[7] or 0,
            'total_tests': row[8] or 0,
        }
    return None


def get_last_test_date():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT last_test_date FROM progress WHERE id=1')
    row = cursor.fetchone()
    conn.close()
    if row and row[0]:
        return datetime.strptime(row[0], '%Y-%m-%d')
    return datetime.now()


def reset_all_scores():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE progress SET
            attention_score  = 0,
            logic_score      = 0,
            processing_score = 0,
            math_score       = 0,
            memory_score     = 0,
            iq_score         = 0,
            last_test_date   = date("now")
        WHERE id = 1
    ''')
    conn.commit()
    conn.close()


def check_and_reset_weekly():
    last_date = get_last_test_date()
    if datetime.now() - last_date > timedelta(days=7):
        reset_all_scores()
