-- Initialize the Student Management System schema.
-- Executed automatically by the MySQL container on first startup when the volume is empty.

CREATE DATABASE IF NOT EXISTS student_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE student_db;

CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id VARCHAR(20) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    department VARCHAR(80) NOT NULL,
    year TINYINT UNSIGNED NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_student_year CHECK (year BETWEEN 1 AND 6)
);

-- Seed sample records idempotently so first-time users see data immediately
INSERT IGNORE INTO students (student_id, full_name, email, department, year, phone_number)
VALUES
    ('STU-2026-001', 'Aarav Sharma', 'aarav.sharma@example.edu', 'Computer Science', 3, '+91 9876543210'),
    ('STU-2026-002', 'Priya Nair', 'priya.nair@example.edu', 'Electronics & Communication', 2, '+91 9876501234'),
    ('STU-2026-003', 'Rohan Verma', 'rohan.verma@example.edu', 'Mechanical Engineering', 4, '+91 9811223344');
