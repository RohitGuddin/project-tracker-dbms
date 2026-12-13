-- ============================================================================
-- Project Management and Task Tracking System
-- File: test_cases.sql
-- Purpose: Verify valid inserts, CHECK constraints, foreign keys, and
--          ON DELETE RESTRICT behavior.
--
-- HOW TO RUN:
--   Use the -f (force) flag so MariaDB continues after expected constraint errors:
--     mariadb -f -u root -p project_tracker < test_cases.sql
-- ============================================================================

USE project_tracker;

-- ============================================================================
-- SECTION 1: VALID DATA INSERTION TESTS (Should SUCCEED)
-- ============================================================================

-- Test 1.1: Valid Project where deadline == start_date (boundary of deadline >= start_date)
INSERT INTO Project (name, start_date, deadline)
VALUES ('One-Day Security Audit', '2026-12-20', '2026-12-20');

-- Test 1.2: Valid Task using default priority ('Medium') and default status ('To Do')
INSERT INTO Task (project_id, emp_id, title, due_date)
VALUES (
    (SELECT project_id FROM Project WHERE name = 'One-Day Security Audit'),
    8,
    'Verify firewall audit logs',
    '2026-12-20'
);

-- Verify defaults were applied
SELECT task_id, project_id, emp_id, title, priority, status, due_date
FROM Task
WHERE title = 'Verify firewall audit logs';

-- Clean up valid test records
DELETE FROM Task WHERE title = 'Verify firewall audit logs';
DELETE FROM Project WHERE name = 'One-Day Security Audit';

-- ============================================================================
-- SECTION 2: CHECK CONSTRAINT TESTS (Should FAIL with ERROR 4025)
-- ============================================================================

-- Test 2.1: Project deadline earlier than start_date (violates chk_project_dates)
-- Expected: ERROR 4025 (23000): CONSTRAINT `chk_project_dates` failed
INSERT INTO Project (name, start_date, deadline)
VALUES ('Invalid Date Project', '2026-12-30', '2026-12-01');

-- Test 2.2: Invalid Task priority (violates chk_task_priority)
-- Expected: ERROR 4025 (23000): CONSTRAINT `chk_task_priority` failed
INSERT INTO Task (project_id, emp_id, title, priority, status, due_date)
VALUES (1, 1, 'Invalid Priority Task', 'Urgent', 'To Do', '2026-12-25');

-- Test 2.3: Invalid Task status (violates chk_task_status)
-- Expected: ERROR 4025 (23000): CONSTRAINT `chk_task_status` failed
INSERT INTO Task (project_id, emp_id, title, priority, status, due_date)
VALUES (1, 1, 'Invalid Status Task', 'High', 'Blocked', '2026-12-25');

-- ============================================================================
-- SECTION 3: FOREIGN KEY CONSTRAINT TESTS (Should FAIL with ERROR 1452)
-- ============================================================================

-- Test 3.1: Non-existent project_id (violates fk_task_project)
-- Expected: ERROR 1452 (23000): Cannot add or update a child row
INSERT INTO Task (project_id, emp_id, title, priority, status, due_date)
VALUES (999, 1, 'Orphan Project Task', 'Medium', 'To Do', '2026-12-25');

-- Test 3.2: Non-existent emp_id (violates fk_task_emp)
-- Expected: ERROR 1452 (23000): Cannot add or update a child row
INSERT INTO Task (project_id, emp_id, title, priority, status, due_date)
VALUES (1, 999, 'Orphan Employee Task', 'Medium', 'To Do', '2026-12-25');

-- ============================================================================
-- SECTION 4: DELETION RESTRICTION TESTS (Should FAIL with ERROR 1451)
-- ============================================================================

-- Test 4.1: Delete an Employee who has assigned tasks (violates fk_task_emp ON DELETE RESTRICT)
-- Expected: ERROR 1451 (23000): Cannot delete or update a parent row
DELETE FROM Employee WHERE emp_id = 1;

-- Test 4.2: Delete a Project that has tasks (violates fk_task_project ON DELETE RESTRICT)
-- Expected: ERROR 1451 (23000): Cannot delete or update a parent row
DELETE FROM Project WHERE project_id = 1;

-- ============================================================================
-- SECTION 5: UNIQUE & NOT NULL CONSTRAINT TESTS (Should FAIL)
-- ============================================================================

-- Test 5.1: Duplicate Project name (violates UNIQUE constraint on Project.name)
-- Expected: ERROR 1062 (23000): Duplicate entry 'Mobile Banking App'
INSERT INTO Project (name, start_date, deadline)
VALUES ('Mobile Banking App', '2026-12-01', '2026-12-31');

-- Test 5.2: NULL Employee name (violates NOT NULL constraint)
-- Expected: ERROR 1048 (23000): Column 'name' cannot be null
INSERT INTO Employee (name, role)
VALUES (NULL, 'Tester');

