
import sqlite3
from datetime import datetime

DB_NAME = "quizbot.db"


def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_connection() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                total_score INTEGER DEFAULT 0,
                total_quizzes INTEGER DEFAULT 0,
                total_correct INTEGER DEFAULT 0
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS quiz_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                guild_id INTEGER,
                category TEXT NOT NULL,
                correct_answers INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                points INTEGER NOT NULL,
                played_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES players(user_id)
            )
        """)


def add_result(user_id, username, guild_id, category,
               correct_answers, total_questions, points):

    with get_connection() as db:
        db.execute("""
            INSERT INTO players (
                user_id, username, total_score,
                total_quizzes, total_correct
            )
            VALUES (?, ?, ?, 1, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                total_score = players.total_score + excluded.total_score,
                total_quizzes = players.total_quizzes + 1,
                total_correct = players.total_correct + excluded.total_correct
        """, (
            user_id, username, points, correct_answers
        ))

        db.execute("""
            INSERT INTO quiz_history (
                user_id, username, guild_id, category,
                correct_answers, total_questions, points, played_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            username,
            guild_id,
            category,
            correct_answers,
            total_questions,
            points,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))


def get_score(user_id):
    with get_connection() as db:
        result = db.execute("""
            SELECT total_score
            FROM players
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        return result["total_score"] if result else 0


def get_leaderboard(limit=10):
    with get_connection() as db:
        return db.execute("""
            SELECT username, total_score, total_quizzes
            FROM players
            ORDER BY total_score DESC, total_quizzes DESC
            LIMIT ?
        """, (limit,)).fetchall()


def get_history(user_id, limit=10):
    with get_connection() as db:
        return db.execute("""
            SELECT category, correct_answers, total_questions,
                   points, played_at
            FROM quiz_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (user_id, limit)).fetchall()
