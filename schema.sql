-- ============================================================================
-- Project Management and Task Tracking System
-- File: schema.sql
-- Purpose: Create the project_tracker database, tables, constraints, and indexes
-- Compatible with: MariaDB 10.11+ / MySQL 8.0+
-- ============================================================================

CREATE DATABASE IF NOT EXISTS project_tracker
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE project_tracker;

-- Drop tables in reverse dependency order for clean re-execution
DROP TABLE IF EXISTS Task;
DROP TABLE IF EXISTS Project;
DROP TABLE IF EXISTS Employee;

-- ----------------------------------------------------------------------------
-- 1. Employee Table
-- Stores team members and their roles.
-- ----------------------------------------------------------------------------
CREATE TABLE Employee (
    emp_id INT AUTO_INCREMENT PRIMARY KEY,
    name   VARCHAR(50) NOT NULL,
    role   VARCHAR(40) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 2. Project Table
-- Stores project metadata, start dates, and deadlines.
-- ----------------------------------------------------------------------------
CREATE TABLE Project (
    project_id INT AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(80) NOT NULL UNIQUE,
    start_date DATE NOT NULL,
    deadline   DATE NOT NULL,
    CONSTRAINT chk_project_dates CHECK (deadline >= start_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- 3. Task Table
-- Stores tasks assigned to employees under specific projects.
-- ----------------------------------------------------------------------------
CREATE TABLE Task (
    task_id    INT AUTO_INCREMENT PRIMARY KEY,
    project_id INT NOT NULL,
    emp_id     INT NOT NULL,
    title      VARCHAR(100) NOT NULL,
    priority   VARCHAR(10) NOT NULL DEFAULT 'Medium',
    status     VARCHAR(15) NOT NULL DEFAULT 'To Do',
    due_date   DATE NOT NULL,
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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ----------------------------------------------------------------------------
-- Indexes for query optimization
-- ----------------------------------------------------------------------------
CREATE INDEX idx_task_project    ON Task(project_id);
CREATE INDEX idx_task_emp        ON Task(emp_id);
CREATE INDEX idx_task_status_due ON Task(status, due_date);

