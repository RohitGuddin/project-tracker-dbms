-- ============================================================================
-- Project Management and Task Tracking System
-- File: insert_data.sql
-- Purpose: Populate Employee (8), Project (5), and Task (26) sample records
-- Compatible with: MariaDB 10.11+ / MySQL 8.0+
-- ============================================================================

USE project_tracker;

-- ----------------------------------------------------------------------------
-- 1. Insert 8 Employees
-- Note: Employee 8 (Meera Krishnan) intentionally has no tasks assigned
--       to demonstrate unassigned-employee reporting.
-- ----------------------------------------------------------------------------
INSERT INTO Employee (name, role) VALUES
('Aarav Sharma',   'Project Manager'),
('Priya Nair',     'Backend Developer'),
('Rohan Verma',    'Frontend Developer'),
('Sneha Iyer',     'Database Administrator'),
('Vikram Patel',   'QA Engineer'),
('Ananya Gupta',   'UI/UX Designer'),
('Kabir Mehta',    'DevOps Engineer'),
('Meera Krishnan', 'Business Analyst');

-- ----------------------------------------------------------------------------
-- 2. Insert 5 Projects
-- ----------------------------------------------------------------------------
INSERT INTO Project (name, start_date, deadline) VALUES
('Customer Portal Revamp',      '2026-10-01', '2026-12-20'),
('Mobile Banking App',          '2026-09-15', '2026-12-30'),
('Inventory Management System', '2026-08-01', '2026-11-30'),
('Data Analytics Pipeline',     '2026-11-01', '2027-01-25'),
('Cloud Migration Initiative',  '2026-11-15', '2027-02-28');

-- ----------------------------------------------------------------------------
-- 3. Insert 26 Tasks
-- ----------------------------------------------------------------------------
INSERT INTO Task (project_id, emp_id, title, priority, status, due_date) VALUES
-- Project 1: Customer Portal Revamp (6 tasks)
(1, 1, 'Finalize portal requirements',           'High',     'Done',        '2026-10-10'),
(1, 6, 'Design responsive dashboard wireframes', 'High',     'Done',        '2026-10-25'),
(1, 3, 'Build login and profile UI',             'Critical', 'In Progress', '2026-12-05'),
(1, 2, 'Implement session authentication API',   'Critical', 'Done',        '2026-11-15'),
(1, 5, 'Run cross-browser UI test suite',        'Medium',   'To Do',       '2026-12-18'),
(1, 4, 'Optimize customer query indexes',        'Low',      'To Do',       '2026-12-19'),

-- Project 2: Mobile Banking App (6 tasks)
(2, 1, 'Approve security compliance checklist',  'Critical', 'Done',        '2026-09-28'),
(2, 2, 'Develop fund transfer microservice',     'Critical', 'In Progress', '2026-12-01'),
(2, 3, 'Create transaction history screen',      'High',     'Done',        '2026-11-20'),
(2, 4, 'Design encrypted ledger schema',         'High',     'Done',        '2026-10-18'),
(2, 5, 'Perform penetration and load testing',   'Critical', 'To Do',       '2026-12-10'),
(2, 6, 'Refine mobile onboarding flow',          'Medium',   'In Progress', '2026-12-26'),

-- Project 3: Inventory Management System (5 tasks - 100% Done)
(3, 4, 'Create stock and supplier tables',       'High',     'Done',        '2026-08-20'),
(3, 2, 'Build REST endpoints for inventory',     'High',     'Done',        '2026-09-25'),
(3, 3, 'Implement warehouse stock dashboard',    'Medium',   'Done',        '2026-10-15'),
(3, 5, 'Execute end-to-end UAT scenarios',       'High',     'Done',        '2026-11-10'),
(3, 7, 'Deploy inventory service to staging',    'Medium',   'Done',        '2026-11-25'),

-- Project 4: Data Analytics Pipeline (5 tasks)
(4, 4, 'Set up star schema data warehouse',      'Critical', 'Done',        '2026-11-20'),
(4, 2, 'Write ETL ingestion batch jobs',         'High',     'In Progress', '2026-12-08'),
(4, 7, 'Configure automated pipeline scheduler', 'High',     'To Do',       '2026-12-28'),
(4, 5, 'Validate data reconciliation rules',     'Medium',   'To Do',       '2027-01-10'),
(4, 1, 'Review KPI reporting specifications',    'Medium',   'Done',        '2026-11-28'),

-- Project 5: Cloud Migration Initiative (4 tasks)
(5, 7, 'Provision container orchestration cluster', 'Critical', 'In Progress', '2026-12-22'),
(5, 4, 'Plan zero-downtime database migration',    'Critical', 'To Do',       '2027-01-15'),
(5, 2, 'Containerize legacy billing service',       'High',     'To Do',       '2027-01-30'),
(5, 6, 'Document cloud architecture runbook',      'Low',      'To Do',       '2027-02-15');

