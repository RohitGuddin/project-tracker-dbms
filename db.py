"""Database abstraction layer supporting SQLite (default) and MariaDB/MySQL."""

import os
import sqlite3
from pathlib import Path
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

BASE_DIR = Path(__file__).resolve().parent
SQLITE_PATH = BASE_DIR / "project_tracker.db"

DB_BACKEND = os.getenv("DB_BACKEND", "sqlite").strip().lower()


def is_mysql() -> bool:
    """Return True when configured to use MariaDB/MySQL."""
    return DB_BACKEND in {"mysql", "mariadb"}


def _sqlite_schema_and_seed(conn: sqlite3.Connection) -> None:
    """Initialize SQLite tables, constraints, indexes, view, and sample data."""
    conn.executescript(
        """
        PRAGMA foreign_keys = ON;

        CREATE TABLE IF NOT EXISTS Employee (
            emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name   TEXT NOT NULL,
            role   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS Project (
            project_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL UNIQUE,
            start_date TEXT NOT NULL,
            deadline   TEXT NOT NULL,
            CONSTRAINT chk_project_dates CHECK (deadline >= start_date)
        );

        CREATE TABLE IF NOT EXISTS Task (
            task_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            emp_id     INTEGER NOT NULL,
            title      TEXT NOT NULL,
            priority   TEXT NOT NULL DEFAULT 'Medium',
            status     TEXT NOT NULL DEFAULT 'To Do',
            due_date   TEXT NOT NULL,
            CONSTRAINT fk_task_project FOREIGN KEY (project_id)
                REFERENCES Project(project_id)
                ON DELETE RESTRICT
                ON UPDATE CASCADE,
            CONSTRAINT fk_task_emp FOREIGN KEY (emp_id)
                REFERENCES Employee(emp_id)
                ON DELETE RESTRICT
                ON UPDATE CASCADE,
            CONSTRAINT chk_task_priority CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
            CONSTRAINT chk_task_status   CHECK (status IN ('To Do', 'In Progress', 'Done'))
        );

        CREATE INDEX IF NOT EXISTS idx_task_project    ON Task(project_id);
        CREATE INDEX IF NOT EXISTS idx_task_emp        ON Task(emp_id);
        CREATE INDEX IF NOT EXISTS idx_task_status_due ON Task(status, due_date);

        DROP VIEW IF EXISTS vw_overdue_tasks;
        CREATE VIEW vw_overdue_tasks AS
        SELECT
            t.task_id,
            t.title AS task_title,
            p.project_id,
            p.name  AS project_name,
            e.emp_id,
            e.name  AS assigned_to,
            e.role  AS employee_role,
            t.priority,
            t.status,
            t.due_date,
            CAST(julianday(date('now')) - julianday(t.due_date) AS INTEGER) AS days_overdue
        FROM Task t
        INNER JOIN Project p  ON t.project_id = p.project_id
        INNER JOIN Employee e ON t.emp_id     = e.emp_id
        WHERE t.due_date < date('now')
          AND t.status <> 'Done'
        ORDER BY t.due_date ASC;
        """
    )

    existing = conn.execute("SELECT COUNT(*) FROM Employee").fetchone()[0]
    if existing == 0:
        conn.executemany(
            "INSERT INTO Employee (name, role) VALUES (?, ?)",
            [
                ("Aarav Sharma", "Project Manager"),
                ("Priya Nair", "Backend Developer"),
                ("Rohan Verma", "Frontend Developer"),
                ("Sneha Iyer", "Database Administrator"),
                ("Vikram Patel", "QA Engineer"),
                ("Ananya Gupta", "UI/UX Designer"),
                ("Kabir Mehta", "DevOps Engineer"),
                ("Meera Krishnan", "Business Analyst"),
            ],
        )
        conn.executemany(
            "INSERT INTO Project (name, start_date, deadline) VALUES (?, ?, ?)",
            [
                ("Customer Portal Revamp", "2026-10-01", "2026-12-20"),
                ("Mobile Banking App", "2026-09-15", "2026-12-30"),
                ("Inventory Management System", "2026-08-01", "2026-11-30"),
                ("Data Analytics Pipeline", "2026-11-01", "2027-01-25"),
                ("Cloud Migration Initiative", "2026-11-15", "2027-02-28"),
            ],
        )
        conn.executemany(
            "INSERT INTO Task (project_id, emp_id, title, priority, status, due_date) VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, 1, "Finalize portal requirements", "High", "Done", "2026-10-10"),
                (1, 6, "Design responsive dashboard wireframes", "High", "Done", "2026-10-25"),
                (1, 3, "Build login and profile UI", "Critical", "In Progress", "2026-12-05"),
                (1, 2, "Implement session authentication API", "Critical", "Done", "2026-11-15"),
                (1, 5, "Run cross-browser UI test suite", "Medium", "To Do", "2026-12-18"),
                (1, 4, "Optimize customer query indexes", "Low", "To Do", "2026-12-19"),
                (2, 1, "Approve security compliance checklist", "Critical", "Done", "2026-09-28"),
                (2, 2, "Develop fund transfer microservice", "Critical", "In Progress", "2026-12-01"),
                (2, 3, "Create transaction history screen", "High", "Done", "2026-11-20"),
                (2, 4, "Design encrypted ledger schema", "High", "Done", "2026-10-18"),
                (2, 5, "Perform penetration and load testing", "Critical", "To Do", "2026-12-10"),
                (2, 6, "Refine mobile onboarding flow", "Medium", "In Progress", "2026-12-26"),
                (3, 4, "Create stock and supplier tables", "High", "Done", "2026-08-20"),
                (3, 2, "Build REST endpoints for inventory", "High", "Done", "2026-09-25"),
                (3, 3, "Implement warehouse stock dashboard", "Medium", "Done", "2026-10-15"),
                (3, 5, "Execute end-to-end UAT scenarios", "High", "Done", "2026-11-10"),
                (3, 7, "Deploy inventory service to staging", "Medium", "Done", "2026-11-25"),
                (4, 4, "Set up star schema data warehouse", "Critical", "Done", "2026-11-20"),
                (4, 2, "Write ETL ingestion batch jobs", "High", "In Progress", "2026-12-08"),
                (4, 7, "Configure automated pipeline scheduler", "High", "To Do", "2026-12-28"),
                (4, 5, "Validate data reconciliation rules", "Medium", "To Do", "2027-01-10"),
                (4, 1, "Review KPI reporting specifications", "Medium", "Done", "2026-11-28"),
                (5, 7, "Provision container orchestration cluster", "Critical", "In Progress", "2026-12-22"),
                (5, 4, "Plan zero-downtime database migration", "Critical", "To Do", "2027-01-15"),
                (5, 2, "Containerize legacy billing service", "High", "To Do", "2027-01-30"),
                (5, 6, "Document cloud architecture runbook", "Low", "To Do", "2027-02-15"),
            ],
        )
        conn.commit()


def init_db() -> None:
    """Ensure the SQLite database exists and is seeded when using SQLite."""
    if is_mysql():
        return
    conn = sqlite3.connect(SQLITE_PATH)
    try:
        _sqlite_schema_and_seed(conn)
    finally:
        conn.close()


def get_connection() -> Any:
    """Open a connection to the configured database backend."""
    if is_mysql():
        return pymysql.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "project_tracker"),
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=False,
        )
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _adapt_sql(sql: str) -> str:
    """Convert `?` placeholders to `%s` when running on MariaDB/MySQL."""
    return sql.replace("?", "%s") if is_mysql() else sql


def query_all(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """Execute a SELECT query and return all rows as dicts."""
    conn = get_connection()
    try:
        adapted = _adapt_sql(sql)
        if is_mysql():
            with conn.cursor() as cur:
                cur.execute(adapted, params)
                return list(cur.fetchall())
        rows = conn.execute(adapted, params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def query_one(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    """Execute a SELECT query and return a single row as a dict."""
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: tuple[Any, ...] = ()) -> int:
    """Execute an INSERT, UPDATE, or DELETE statement and return affected rows."""
    conn = get_connection()
    try:
        adapted = _adapt_sql(sql)
        if is_mysql():
            with conn.cursor() as cur:
                affected = cur.execute(adapted, params)
            conn.commit()
            return affected
        cur = conn.execute(adapted, params)
        conn.commit()
        return cur.rowcount
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
