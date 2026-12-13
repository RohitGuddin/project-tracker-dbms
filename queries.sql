-- ============================================================================
-- Project Management and Task Tracking System
-- File: queries.sql
-- Purpose: 10 core SQL queries + bonus RANK() window function query
-- Compatible with: MariaDB 10.11+ / MySQL 8.0+
-- ============================================================================

USE project_tracker;

-- ----------------------------------------------------------------------------
-- Query 1: Employee Management (CRUD Demonstration)
-- Demonstrates SELECT, INSERT, UPDATE, and DELETE on the Employee table
-- using a temporary record so the 8 core sample employees remain intact.
-- ----------------------------------------------------------------------------
SELECT emp_id, name, role
FROM Employee
ORDER BY emp_id;

INSERT INTO Employee (name, role)
VALUES ('Siddharth Rao', 'Junior Developer');

UPDATE Employee
SET role = 'Software Engineer'
WHERE name = 'Siddharth Rao';

SELECT emp_id, name, role
FROM Employee
WHERE name = 'Siddharth Rao';

DELETE FROM Employee
WHERE name = 'Siddharth Rao';

-- ----------------------------------------------------------------------------
-- Query 2: Project Management Overview
-- Lists all projects with their start dates, deadlines, and total duration.
-- ----------------------------------------------------------------------------
SELECT
    project_id,
    name                             AS project_name,
    start_date,
    deadline,
    DATEDIFF(deadline, start_date)   AS duration_days,
    DATEDIFF(deadline, CURDATE())    AS days_remaining
FROM Project
ORDER BY deadline ASC;

-- ----------------------------------------------------------------------------
-- Query 3: Detailed Task Assignment List
-- Shows every task with its project name, assigned employee, priority, and status.
-- ----------------------------------------------------------------------------
SELECT
    t.task_id,
    p.name     AS project_name,
    t.title    AS task_title,
    e.name     AS assigned_to,
    e.role     AS employee_role,
    t.priority,
    t.status,
    t.due_date
FROM Task t
INNER JOIN Project p  ON t.project_id = p.project_id
INNER JOIN Employee e ON t.emp_id     = e.emp_id
ORDER BY p.project_id, t.due_date ASC;

-- ----------------------------------------------------------------------------
-- Query 4: Task Summary by Priority and Status
-- Aggregates task counts grouped by priority and status.
-- ----------------------------------------------------------------------------
SELECT
    priority,
    status,
    COUNT(*) AS task_count
FROM Task
GROUP BY priority, status
ORDER BY FIELD(priority, 'Critical', 'High', 'Medium', 'Low'),
         FIELD(status, 'To Do', 'In Progress', 'Done');

-- ----------------------------------------------------------------------------
-- Query 5: Overdue Task Identification
-- Finds all incomplete tasks whose due_date has already passed.
-- ----------------------------------------------------------------------------
SELECT
    t.task_id,
    t.title                         AS task_title,
    p.name                          AS project_name,
    e.name                          AS assigned_to,
    t.priority,
    t.status,
    t.due_date,
    DATEDIFF(CURDATE(), t.due_date) AS days_overdue
FROM Task t
INNER JOIN Project p  ON t.project_id = p.project_id
INNER JOIN Employee e ON t.emp_id     = e.emp_id
WHERE t.due_date < CURDATE()
  AND t.status <> 'Done'
ORDER BY days_overdue DESC,
         FIELD(t.priority, 'Critical', 'High', 'Medium', 'Low');

-- ----------------------------------------------------------------------------
-- Query 6: Employee Workload Report
-- Summarizes total, To Do, In Progress, Done, and overdue tasks per employee.
-- ----------------------------------------------------------------------------
SELECT
    e.emp_id,
    e.name AS employee_name,
    e.role,
    COUNT(t.task_id) AS total_tasks,
    SUM(CASE WHEN t.status = 'To Do'       THEN 1 ELSE 0 END) AS todo_tasks,
    SUM(CASE WHEN t.status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress_tasks,
    SUM(CASE WHEN t.status = 'Done'        THEN 1 ELSE 0 END) AS completed_tasks,
    SUM(CASE WHEN t.due_date < CURDATE() AND t.status <> 'Done' THEN 1 ELSE 0 END) AS overdue_tasks
FROM Employee e
LEFT JOIN Task t ON e.emp_id = t.emp_id
GROUP BY e.emp_id, e.name, e.role
ORDER BY total_tasks DESC, e.emp_id ASC;

-- ----------------------------------------------------------------------------
-- Query 7: Project Completion Percentage
-- Calculates completion percentage for each project based on 'Done' tasks.
-- ----------------------------------------------------------------------------
SELECT
    p.project_id,
    p.name AS project_name,
    COUNT(t.task_id) AS total_tasks,
    SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) AS completed_tasks,
    COALESCE(
        ROUND(100.0 * SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) / NULLIF(COUNT(t.task_id), 0), 2),
        0.00
    ) AS completion_percentage
FROM Project p
LEFT JOIN Task t ON p.project_id = t.project_id
GROUP BY p.project_id, p.name
ORDER BY completion_percentage DESC, p.project_id ASC;

-- ----------------------------------------------------------------------------
-- Query 8: Upcoming Project Deadlines (Next 30 Days)
-- Identifies projects whose deadline falls within the next 30 days.
-- ----------------------------------------------------------------------------
SELECT
    p.project_id,
    p.name                        AS project_name,
    p.start_date,
    p.deadline,
    DATEDIFF(p.deadline, CURDATE()) AS days_left,
    COUNT(t.task_id)              AS remaining_open_tasks
FROM Project p
LEFT JOIN Task t
       ON p.project_id = t.project_id
      AND t.status <> 'Done'
WHERE p.deadline BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)
GROUP BY p.project_id, p.name, p.start_date, p.deadline
ORDER BY p.deadline ASC;

-- ----------------------------------------------------------------------------
-- Query 9: Employees Without Assigned Tasks
-- Lists employees who currently have zero tasks assigned to them.
-- ----------------------------------------------------------------------------
SELECT
    e.emp_id,
    e.name AS employee_name,
    e.role
FROM Employee e
LEFT JOIN Task t ON e.emp_id = t.emp_id
WHERE t.task_id IS NULL
ORDER BY e.emp_id ASC;

-- ----------------------------------------------------------------------------
-- Query 10: Overdue Tasks Summary via View (vw_overdue_tasks)
-- Uses the vw_overdue_tasks view (created in views.sql) to summarize overdue work.
-- ----------------------------------------------------------------------------
SELECT
    task_id,
    task_title,
    project_name,
    assigned_to,
    priority,
    status,
    due_date,
    days_overdue
FROM vw_overdue_tasks;

-- ----------------------------------------------------------------------------
-- Bonus Query (11): Employee Performance Ranking using RANK() Window Function
-- Ranks employees by number of completed ('Done') tasks, handling ties cleanly.
-- ----------------------------------------------------------------------------
SELECT
    e.emp_id,
    e.name AS employee_name,
    e.role,
    COUNT(t.task_id) AS total_assigned_tasks,
    SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) AS completed_tasks,
    RANK() OVER (
        ORDER BY SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) DESC
    ) AS completion_rank
FROM Employee e
LEFT JOIN Task t ON e.emp_id = t.emp_id
GROUP BY e.emp_id, e.name, e.role
ORDER BY completion_rank ASC, total_assigned_tasks DESC, e.emp_id ASC;

