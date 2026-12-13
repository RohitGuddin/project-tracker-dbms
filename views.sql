-- ============================================================================
-- Project Management and Task Tracking System
-- File: views.sql
-- Purpose: Create database views for reporting
-- Compatible with: MariaDB 10.11+ / MySQL 8.0+
-- ============================================================================

USE project_tracker;

-- ----------------------------------------------------------------------------
-- View: vw_overdue_tasks
-- Lists all tasks that are past their due_date and not yet marked 'Done',
-- along with project name, assigned employee details, and days overdue.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_overdue_tasks AS
SELECT
    t.task_id,
    t.title                        AS task_title,
    p.project_id,
    p.name                         AS project_name,
    e.emp_id,
    e.name                         AS assigned_to,
    e.role                         AS employee_role,
    t.priority,
    t.status,
    t.due_date,
    DATEDIFF(CURDATE(), t.due_date) AS days_overdue
FROM Task t
INNER JOIN Project p  ON t.project_id = p.project_id
INNER JOIN Employee e ON t.emp_id     = e.emp_id
WHERE t.due_date < CURDATE()
  AND t.status <> 'Done'
ORDER BY t.due_date ASC;

-- Verify the view
SELECT * FROM vw_overdue_tasks;

