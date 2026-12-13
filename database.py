
import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "pathpilot.db"


def get_connection():
    connection = sqlite3.connect(DB_FILE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:

        # Existing student table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                skills TEXT NOT NULL,
                interests TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # New user accounts table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Add account_id to existing students table if needed
        columns = [
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(students)"
            ).fetchall()
        ]

        if "account_id" not in columns:
            connection.execute("""
                ALTER TABLE students
                ADD COLUMN account_id INTEGER
                REFERENCES users(id)
            """)

        # Existing career goals table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS career_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL UNIQUE,
                career_name TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)

        # Existing skill progress table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS skill_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                skill TEXT NOT NULL,
                status TEXT DEFAULT 'Not Started'
                    CHECK(status IN (
                        'Not Started', 'Learning', 'Completed'
                    )),
                FOREIGN KEY (student_id) REFERENCES students(id),
                UNIQUE(student_id, skill)
            )
        """)

        # Existing milestones table
        connection.execute("""
            CREATE TABLE IF NOT EXISTS milestones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                status TEXT DEFAULT 'Not Started',
                FOREIGN KEY (student_id) REFERENCES students(id),
                UNIQUE(student_id, title)
            )
        """)


# -------------------------------
# USER REGISTRATION AND LOGIN
# -------------------------------

def create_user(name, email, password):
    password_hash = generate_password_hash(password)

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (name.strip(), email.strip().lower(), password_hash)
        )
        return cursor.lastrowid


def get_user_by_email(email):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT * FROM users
            WHERE email = ?
            """,
            (email.strip().lower(),)
        ).fetchone()


def get_user_by_id(user_id):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT id, name, email, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()


def verify_user(email, password):
    user = get_user_by_email(email)

    if user and check_password_hash(
        user["password_hash"], password
    ):
        return user

    return None


# -------------------------------
# STUDENT PROFILE FUNCTIONS
# -------------------------------

def save_student(name, skills, interests, account_id=None):
    with get_connection() as connection:

        if account_id is not None:
            existing = connection.execute(
                """
                SELECT id FROM students
                WHERE account_id = ?
                """,
                (account_id,)
            ).fetchone()

            if existing:
                connection.execute(
                    """
                    UPDATE students
                    SET name = ?, skills = ?, interests = ?
                    WHERE account_id = ?
                    """,
                    (
                        name,
                        ", ".join(sorted(skills)),
                        ", ".join(sorted(interests)),
                        account_id
                    )
                )
                return existing["id"]

        cursor = connection.execute(
            """
            INSERT INTO students
            (name, skills, interests, account_id)
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                ", ".join(sorted(skills)),
                ", ".join(sorted(interests)),
                account_id
            )
        )

        return cursor.lastrowid


def get_student_by_account(account_id):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT * FROM students
            WHERE account_id = ?
            """,
            (account_id,)
        ).fetchone()


def get_all_students():
    with get_connection() as connection:
        return connection.execute(
            "SELECT * FROM students ORDER BY created_at DESC"
        ).fetchall()


# -------------------------------
# CAREER GOALS
# -------------------------------

def save_career_goal(student_id, career_name):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO career_goals (student_id, career_name)
            VALUES (?, ?)
            ON CONFLICT(student_id)
            DO UPDATE SET career_name = excluded.career_name
            """,
            (student_id, career_name)
        )


def get_career_goal(student_id):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT career_name FROM career_goals
            WHERE student_id = ?
            """,
            (student_id,)
        ).fetchone()


# -------------------------------
# SKILL PROGRESS
# -------------------------------

def add_skill_progress(student_id, skill):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO skill_progress
            (student_id, skill)
            VALUES (?, ?)
            """,
            (student_id, skill)
        )


def update_skill_status(student_id, skill, status):
    allowed_statuses = ["Not Started", "Learning", "Completed"]

    if status not in allowed_statuses:
        raise ValueError("Invalid skill status")

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE skill_progress
            SET status = ?
            WHERE student_id = ? AND skill = ?
            """,
            (status, student_id, skill)
        )


def get_skill_progress(student_id):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT * FROM skill_progress
            WHERE student_id = ?
            ORDER BY skill
            """,
            (student_id,)
        ).fetchall()


# -------------------------------
# LEARNING MILESTONES
# -------------------------------

def add_milestone(student_id, title):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO milestones
            (student_id, title)
            VALUES (?, ?)
            """,
            (student_id, title)
        )


def get_milestones(student_id):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT * FROM milestones
            WHERE student_id = ?
            ORDER BY id
            """,
            (student_id,)
        ).fetchall()


def update_milestone(student_id, milestone_id, status):
    if status not in ["Not Started", "In Progress", "Completed"]:
        raise ValueError("Invalid milestone status")

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE milestones
            SET status = ?
            WHERE id = ? AND student_id = ?
            """,
            (status, milestone_id, student_id)
        )
