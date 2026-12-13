# Project Management and Task Tracking System

An SQL-only relational database mini-project built for **MariaDB 10.11+** (and MySQL 8.0+ compatible) to manage employees, projects, and tasks, track deadlines and priorities, and generate workload and completion reports.

## Database Overview

- **Database Name:** `project_tracker`
- **Engine:** InnoDB (`utf8mb4`)

### Tables & Relationships

| Table | Purpose | Key Constraints |
| :--- | :--- | :--- |
| `Employee` | Stores employee ID, name, and role | `emp_id` (PK, `AUTO_INCREMENT`), `NOT NULL` on `name` and `role` |
| `Project` | Stores project name, start date, and deadline | `project_id` (PK), `name` (`UNIQUE`), `CHECK (deadline >= start_date)` |
| `Task` | Stores tasks linked to a project and an employee | `task_id` (PK), FK to `Project(project_id)` & `Employee(emp_id)` (`ON DELETE RESTRICT`), `CHECK` on `priority` and `status` |

### Indexes

- `idx_task_project` on `Task(project_id)`
- `idx_task_emp` on `Task(emp_id)`
- `idx_task_status_due` on `Task(status, due_date)`

## Project Files

1. `schema.sql` — Creates `project_tracker`, all three tables (`Employee`, `Project`, `Task`), primary/foreign keys, `CHECK` constraints, and indexes.
2. `insert_data.sql` — Populates **8 employees**, **5 projects**, and **26 tasks**.
3. `views.sql` — Creates the `vw_overdue_tasks` view for incomplete tasks past their due date.
4. `queries.sql` — Contains all **10 core SQL queries** (CRUD, joins, aggregations, overdue tasks, workload, completion %, upcoming deadlines, unassigned employees, view query) plus the **bonus `RANK()` window function** query.
5. `test_cases.sql` — Tests valid insertions/defaults, `CHECK` constraints, foreign key validation, `ON DELETE RESTRICT` behavior, `UNIQUE`, and `NOT NULL` constraints.
6. `README.md` — Project documentation and execution guide.

## How to Execute in MariaDB 10.11

Open a terminal in this directory and run the scripts in order:

```bash
# 1. Create the database, tables, constraints, and indexes
mariadb -u root -p < schema.sql

# 2. Insert the sample dataset (8 employees, 5 projects, 26 tasks)
mariadb -u root -p project_tracker < insert_data.sql

# 3. Create the overdue tasks view
mariadb -u root -p project_tracker < views.sql

# 4. Run all 10 reporting queries + bonus RANK() query
mariadb -u root -p project_tracker < queries.sql

# 5. Run constraint and foreign-key test cases (-f continues past expected errors)
mariadb -f -u root -p project_tracker < test_cases.sql
```

> **Note:** If you are inside the `mariadb` interactive shell (`mariadb -u root -p`), you can also run each script using `SOURCE schema.sql;`, `SOURCE insert_data.sql;`, `SOURCE views.sql;`, and `SOURCE queries.sql;`.

