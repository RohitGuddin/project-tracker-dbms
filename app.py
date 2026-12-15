"""Flask web application for the Project Management and Task Tracking System."""

import os
import sqlite3
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
import pymysql

from db import execute, init_db, is_mysql, query_all, query_one

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "project-tracker-dev-secret")

PRIORITIES = ("Critical", "High", "Medium", "Low")
STATUSES = ("To Do", "In Progress", "Done")

# Initialize SQLite database automatically on startup when not using MariaDB/MySQL
init_db()


def _today_expr() -> str:
    return "CURDATE()" if is_mysql() else "date('now')"


def _date_diff_expr(later_col: str, earlier_col: str) -> str:
    if is_mysql():
        return f"DATEDIFF({later_col}, {earlier_col})"
    return f"CAST(julianday({later_col}) - julianday({earlier_col}) AS INTEGER)"


def _next_30_days_expr() -> str:
    if is_mysql():
        return "DATE_ADD(CURDATE(), INTERVAL 30 DAY)"
    return "date('now', '+30 day')"


def _friendly_db_error(exc: Exception) -> str:
    msg = str(exc)
    lower = msg.lower()
    if "chk_project_dates" in lower:
        return "Project deadline must be on or after the start date."
    if "chk_task_priority" in lower:
        return "Priority must be one of: Low, Medium, High, Critical."
    if "chk_task_status" in lower:
        return "Status must be one of: To Do, In Progress, Done."
    if "unique" in lower or "duplicate entry" in lower:
        return "A project with this name already exists."
    if "foreign key constraint failed" in lower or "1451" in lower or "cannot delete or update a parent row" in lower:
        return "Cannot delete this record because tasks are still assigned to it (ON DELETE RESTRICT)."
    if "1452" in lower or "cannot add or update a child row" in lower:
        return "Selected project or employee does not exist."
    return f"Database error: {msg}"


@app.context_processor
def inject_globals() -> dict:
    return {
        "db_backend_label": "MariaDB / MySQL" if is_mysql() else "SQLite (Local)",
        "priorities": PRIORITIES,
        "statuses": STATUSES,
    }


@app.route("/")
def dashboard():
    today = _today_expr()
    days_left_expr = _date_diff_expr("p.deadline", today)
    next_30 = _next_30_days_expr()

    summary = query_one(
        f"""
        SELECT
            (SELECT COUNT(*) FROM Project)  AS total_projects,
            (SELECT COUNT(*) FROM Employee) AS total_employees,
            (SELECT COUNT(*) FROM Task)     AS total_tasks,
            (SELECT COUNT(*) FROM Task WHERE status = 'Done') AS completed_tasks,
            (SELECT COUNT(*) FROM Task WHERE status = 'In Progress') AS in_progress_tasks,
            (SELECT COUNT(*) FROM Task WHERE due_date < {today} AND status <> 'Done') AS overdue_tasks
        """
    ) or {}

    total_tasks = summary.get("total_tasks") or 0
    completed_tasks = summary.get("completed_tasks") or 0
    summary["overall_pct"] = round((completed_tasks / total_tasks) * 100, 1) if total_tasks else 0.0

    # Query 7: Project completion percentage
    project_progress = query_all(
        """
        SELECT
            p.project_id,
            p.name AS project_name,
            p.start_date,
            p.deadline,
            COUNT(t.task_id) AS total_tasks,
            SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) AS completed_tasks,
            COALESCE(
                ROUND(100.0 * SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) / NULLIF(COUNT(t.task_id), 0), 1),
                0.0
            ) AS completion_percentage
        FROM Project p
        LEFT JOIN Task t ON p.project_id = t.project_id
        GROUP BY p.project_id, p.name, p.start_date, p.deadline
        ORDER BY completion_percentage DESC, p.project_id ASC
        """
    )

    # Query 10: Overdue tasks via vw_overdue_tasks
    overdue_list = query_all("SELECT * FROM vw_overdue_tasks ORDER BY days_overdue DESC")

    # Query 8: Upcoming project deadlines (next 30 days)
    upcoming_deadlines = query_all(
        f"""
        SELECT
            p.project_id,
            p.name AS project_name,
            p.deadline,
            {days_left_expr} AS days_left,
            COUNT(t.task_id) AS remaining_open_tasks
        FROM Project p
        LEFT JOIN Task t ON p.project_id = t.project_id AND t.status <> 'Done'
        WHERE p.deadline BETWEEN {today} AND {next_30}
        GROUP BY p.project_id, p.name, p.deadline
        ORDER BY p.deadline ASC
        """
    )

    # Query 11: Employee ranking using RANK() window function + workload
    leaderboard = query_all(
        """
        SELECT
            e.emp_id,
            e.name AS employee_name,
            e.role,
            COUNT(t.task_id) AS total_tasks,
            SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) AS completed_tasks,
            RANK() OVER (
                ORDER BY SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) DESC
            ) AS completion_rank
        FROM Employee e
        LEFT JOIN Task t ON e.emp_id = t.emp_id
        GROUP BY e.emp_id, e.name, e.role
        ORDER BY completion_rank ASC, total_tasks DESC, e.emp_id ASC
        """
    )

    # Query 9: Employees without assigned tasks
    unassigned_employees = query_all(
        """
        SELECT e.emp_id, e.name, e.role
        FROM Employee e
        LEFT JOIN Task t ON e.emp_id = t.emp_id
        WHERE t.task_id IS NULL
        ORDER BY e.emp_id ASC
        """
    )

    # Chart datasets for interactive Chart.js visualizations
    project_chart_rows = query_all(
        """
        SELECT
            p.name AS project_name,
            SUM(CASE WHEN t.status = 'Done'        THEN 1 ELSE 0 END) AS done_count,
            SUM(CASE WHEN t.status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress_count,
            SUM(CASE WHEN t.status = 'To Do'       THEN 1 ELSE 0 END) AS todo_count
        FROM Project p
        LEFT JOIN Task t ON p.project_id = t.project_id
        GROUP BY p.project_id, p.name
        ORDER BY p.project_id ASC
        """
    )

    status_counts = query_all(
        """
        SELECT status, COUNT(*) AS cnt
        FROM Task
        GROUP BY status
        """
    )

    priority_counts = query_all(
        """
        SELECT priority, COUNT(*) AS cnt
        FROM Task
        GROUP BY priority
        """
    )

    employee_workload = query_all(
        f"""
        SELECT
            e.name AS employee_name,
            SUM(CASE WHEN t.status = 'Done'        THEN 1 ELSE 0 END) AS done_count,
            SUM(CASE WHEN t.status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress_count,
            SUM(CASE WHEN t.status = 'To Do'       THEN 1 ELSE 0 END) AS todo_count,
            SUM(CASE WHEN t.due_date < {today} AND t.status <> 'Done' THEN 1 ELSE 0 END) AS overdue_count
        FROM Employee e
        LEFT JOIN Task t ON e.emp_id = t.emp_id
        GROUP BY e.emp_id, e.name
        ORDER BY e.emp_id ASC
        """
    )

    status_map = {r["status"]: r["cnt"] for r in status_counts}
    priority_map = {r["priority"]: r["cnt"] for r in priority_counts}

    chart_data = {
        "projects": {
            "labels": [r["project_name"] for r in project_chart_rows],
            "done": [r["done_count"] or 0 for r in project_chart_rows],
            "in_progress": [r["in_progress_count"] or 0 for r in project_chart_rows],
            "todo": [r["todo_count"] or 0 for r in project_chart_rows],
        },
        "status": {
            "labels": list(STATUSES),
            "counts": [status_map.get(s, 0) for s in STATUSES],
        },
        "priority": {
            "labels": list(PRIORITIES),
            "counts": [priority_map.get(p, 0) for p in PRIORITIES],
        },
        "employees": {
            "labels": [r["employee_name"] for r in employee_workload],
            "done": [r["done_count"] or 0 for r in employee_workload],
            "in_progress": [r["in_progress_count"] or 0 for r in employee_workload],
            "todo": [r["todo_count"] or 0 for r in employee_workload],
            "overdue": [r["overdue_count"] or 0 for r in employee_workload],
        },
    }

    return render_template(
        "dashboard.html",
        summary=summary,
        project_progress=project_progress,
        overdue_list=overdue_list,
        upcoming_deadlines=upcoming_deadlines,
        leaderboard=leaderboard,
        unassigned_employees=unassigned_employees,
        chart_data=chart_data,
    )


@app.route("/tasks", methods=["GET", "POST"])
def tasks():
    if request.method == "POST":
        project_id = request.form.get("project_id", type=int)
        emp_id = request.form.get("emp_id", type=int)
        title = (request.form.get("title") or "").strip()
        priority = request.form.get("priority", "Medium")
        status = request.form.get("status", "To Do")
        due_date = (request.form.get("due_date") or "").strip()

        if not title or not project_id or not emp_id or not due_date:
            flash("Please fill in all required task fields.", "error")
            return redirect(url_for("tasks"))

        try:
            execute(
                """
                INSERT INTO Task (project_id, emp_id, title, priority, status, due_date)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (project_id, emp_id, title, priority, status, due_date),
            )
            flash(f"Task '{title}' created.", "success")
        except (sqlite3.Error, pymysql.MySQLError) as exc:
            flash(_friendly_db_error(exc), "error")
        return redirect(url_for("tasks"))

    today = _today_expr()
    project_filter = request.args.get("project_id", type=int)
    emp_filter = request.args.get("emp_id", type=int)
    status_filter = request.args.get("status", "").strip()
    priority_filter = request.args.get("priority", "").strip()
    overdue_only = request.args.get("overdue") == "1"

    conditions = []
    params: list = []

    if project_filter:
        conditions.append("t.project_id = ?")
        params.append(project_filter)
    if emp_filter:
        conditions.append("t.emp_id = ?")
        params.append(emp_filter)
    if status_filter in STATUSES:
        conditions.append("t.status = ?")
        params.append(status_filter)
    if priority_filter in PRIORITIES:
        conditions.append("t.priority = ?")
        params.append(priority_filter)
    if overdue_only:
        conditions.append(f"t.due_date < {today} AND t.status <> 'Done'")

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    task_rows = query_all(
        f"""
        SELECT
            t.task_id,
            t.project_id,
            p.name AS project_name,
            t.emp_id,
            e.name AS employee_name,
            e.role AS employee_role,
            t.title,
            t.priority,
            t.status,
            t.due_date,
            CASE WHEN t.due_date < {today} AND t.status <> 'Done' THEN 1 ELSE 0 END AS is_overdue
        FROM Task t
        INNER JOIN Project p  ON t.project_id = p.project_id
        INNER JOIN Employee e ON t.emp_id     = e.emp_id
        {where_clause}
        ORDER BY is_overdue DESC, t.due_date ASC, t.task_id DESC
        """,
        tuple(params),
    )

    projects_list = query_all("SELECT project_id, name FROM Project ORDER BY name ASC")
    employees_list = query_all("SELECT emp_id, name, role FROM Employee ORDER BY name ASC")

    return render_template(
        "tasks.html",
        tasks=task_rows,
        projects=projects_list,
        employees=employees_list,
        filters={
            "project_id": project_filter,
            "emp_id": emp_filter,
            "status": status_filter,
            "priority": priority_filter,
            "overdue": overdue_only,
        },
    )


@app.route("/tasks/<int:task_id>/status", methods=["POST"])
def update_task_status(task_id: int):
    new_status = request.form.get("status", "")
    try:
        execute("UPDATE Task SET status = ? WHERE task_id = ?", (new_status, task_id))
        flash(f"Task #{task_id} updated to '{new_status}'.", "success")
    except (sqlite3.Error, pymysql.MySQLError) as exc:
        flash(_friendly_db_error(exc), "error")
    return redirect(request.referrer or url_for("tasks"))


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id: int):
    try:
        execute("DELETE FROM Task WHERE task_id = ?", (task_id,))
        flash(f"Task #{task_id} deleted.", "success")
    except (sqlite3.Error, pymysql.MySQLError) as exc:
        flash(_friendly_db_error(exc), "error")
    return redirect(request.referrer or url_for("tasks"))


@app.route("/projects", methods=["GET", "POST"])
def projects():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        start_date = (request.form.get("start_date") or "").strip()
        deadline = (request.form.get("deadline") or "").strip()

        if not name or not start_date or not deadline:
            flash("Please provide project name, start date, and deadline.", "error")
            return redirect(url_for("projects"))

        try:
            execute(
                "INSERT INTO Project (name, start_date, deadline) VALUES (?, ?, ?)",
                (name, start_date, deadline),
            )
            flash(f"Project '{name}' created.", "success")
        except (sqlite3.Error, pymysql.MySQLError) as exc:
            flash(_friendly_db_error(exc), "error")
        return redirect(url_for("projects"))

    today = _today_expr()
    duration_expr = _date_diff_expr("p.deadline", "p.start_date")
    days_left_expr = _date_diff_expr("p.deadline", today)

    project_rows = query_all(
        f"""
        SELECT
            p.project_id,
            p.name,
            p.start_date,
            p.deadline,
            {duration_expr}  AS duration_days,
            {days_left_expr} AS days_remaining,
            COUNT(t.task_id) AS total_tasks,
            SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) AS completed_tasks,
            COALESCE(
                ROUND(100.0 * SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) / NULLIF(COUNT(t.task_id), 0), 1),
                0.0
            ) AS completion_percentage
        FROM Project p
        LEFT JOIN Task t ON p.project_id = t.project_id
        GROUP BY p.project_id, p.name, p.start_date, p.deadline
        ORDER BY p.deadline ASC
        """
    )
    return render_template("projects.html", projects=project_rows)


@app.route("/projects/<int:project_id>/delete", methods=["POST"])
def delete_project(project_id: int):
    try:
        execute("DELETE FROM Project WHERE project_id = ?", (project_id,))
        flash(f"Project #{project_id} deleted.", "success")
    except (sqlite3.Error, pymysql.MySQLError) as exc:
        flash(_friendly_db_error(exc), "error")
    return redirect(url_for("projects"))


@app.route("/employees", methods=["GET", "POST"])
def employees():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        role = (request.form.get("role") or "").strip()

        if not name or not role:
            flash("Please provide both employee name and role.", "error")
            return redirect(url_for("employees"))

        try:
            execute("INSERT INTO Employee (name, role) VALUES (?, ?)", (name, role))
            flash(f"Employee '{name}' added.", "success")
        except (sqlite3.Error, pymysql.MySQLError) as exc:
            flash(_friendly_db_error(exc), "error")
        return redirect(url_for("employees"))

    today = _today_expr()
    employee_rows = query_all(
        f"""
        SELECT
            e.emp_id,
            e.name,
            e.role,
            COUNT(t.task_id) AS total_tasks,
            SUM(CASE WHEN t.status = 'To Do'       THEN 1 ELSE 0 END) AS todo_tasks,
            SUM(CASE WHEN t.status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress_tasks,
            SUM(CASE WHEN t.status = 'Done'        THEN 1 ELSE 0 END) AS completed_tasks,
            SUM(CASE WHEN t.due_date < {today} AND t.status <> 'Done' THEN 1 ELSE 0 END) AS overdue_tasks,
            RANK() OVER (
                ORDER BY SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) DESC
            ) AS completion_rank
        FROM Employee e
        LEFT JOIN Task t ON e.emp_id = t.emp_id
        GROUP BY e.emp_id, e.name, e.role
        ORDER BY completion_rank ASC, total_tasks DESC, e.emp_id ASC
        """
    )
    return render_template("employees.html", employees=employee_rows)


@app.route("/employees/<int:emp_id>/role", methods=["POST"])
def update_employee_role(emp_id: int):
    role = (request.form.get("role") or "").strip()
    if not role:
        flash("Role cannot be empty.", "error")
        return redirect(url_for("employees"))
    try:
        execute("UPDATE Employee SET role = ? WHERE emp_id = ?", (role, emp_id))
        flash(f"Updated role for employee #{emp_id}.", "success")
    except (sqlite3.Error, pymysql.MySQLError) as exc:
        flash(_friendly_db_error(exc), "error")
    return redirect(url_for("employees"))


@app.route("/employees/<int:emp_id>/delete", methods=["POST"])
def delete_employee(emp_id: int):
    try:
        execute("DELETE FROM Employee WHERE emp_id = ?", (emp_id,))
        flash(f"Employee #{emp_id} deleted.", "success")
    except (sqlite3.Error, pymysql.MySQLError) as exc:
        flash(_friendly_db_error(exc), "error")
    return redirect(url_for("employees"))


@app.route("/api/health")
def health():
    row = query_one("SELECT COUNT(*) AS task_count FROM Task")
    return jsonify(
        {
            "status": "ok",
            "backend": "mysql" if is_mysql() else "sqlite",
            "tasks": row["task_count"] if row else 0,
        }
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5050"))
    app.run(host="127.0.0.1", port=port, debug=True)

