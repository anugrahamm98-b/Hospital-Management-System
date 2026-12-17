-- =========================================================
-- HOSPITAL MANAGEMENT SYSTEM
-- PHASE 2
-- DATABASE CREATION AND DATA PREPARATION
-- =========================================================


-- =========================================================
-- 1. CREATE DATABASE
-- =========================================================

CREATE DATABASE IF NOT EXISTS hospital_management;

USE hospital_management;


-- =========================================================
-- 2. CREATE DEPARTMENT TABLE
-- =========================================================

CREATE TABLE IF NOT EXISTS department (
    department_id INT PRIMARY KEY AUTO_INCREMENT,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(100)
);


-- =========================================================
-- 3. CREATE PATIENT TABLE
-- =========================================================

CREATE TABLE IF NOT EXISTS patient (-
    patient_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE,
    gender VARCHAR(20),
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(100) UNIQUE,
    address VARCHAR(255)
);


-- =========================================================
-- 4. CREATE DOCTOR TABLE
-- =========================================================

CREATE TABLE IF NOT EXISTS doctor (
    doctor_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    specialization VARCHAR(100) NOT NULL,
    phone VARCHAR(15),
    email VARCHAR(100) UNIQUE,
    department_id INT NOT NULL,

    FOREIGN KEY (department_id)
        REFERENCES department(department_id)
);


-- =========================================================
-- 5. CREATE APPOINTMENT TABLE
-- =========================================================

CREATE TABLE IF NOT EXISTS appointment (
    appointment_id INT PRIMARY KEY AUTO_INCREMENT,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    status VARCHAR(30) NOT NULL,
    reason VARCHAR(255),

    FOREIGN KEY (patient_id)
        REFERENCES patient(patient_id),

    FOREIGN KEY (doctor_id)
        REFERENCES doctor(doctor_id)
);


-- =========================================================
-- 6. INSERT DEPARTMENT DATA
-- =========================================================

INSERT IGNORE INTO department
(department_name, location)
VALUES
('Cardiology', 'Block A'),
('Neurology', 'Block B'),
('Pediatrics', 'Block C'),
('General Medicine', 'Block D');


-- =========================================================
-- 7. INSERT PATIENT DATA
-- =========================================================

INSERT IGNORE INTO patient
(first_name, last_name, date_of_birth, gender, phone, email, address)
VALUES
('Rahul', 'Kumar', '2000-05-12', 'Male',
 '9876543210', 'rahul@example.com', 'Kochi'),

('Anjali', 'Nair', '1999-08-20', 'Female',
 '9876543211', 'anjali@example.com', 'Kozhikode'),

('Arjun', 'Das', '2001-02-15', 'Male',
 '9876543212', 'arjun@example.com', 'Thrissur');


-- =========================================================
-- 8. INSERT DOCTOR DATA
-- =========================================================

INSERT IGNORE INTO doctor
(first_name, last_name, specialization,
 phone, email, department_id)
VALUES
('Anu', 'Sharma', 'Cardiologist',
 '9876500001', 'anu@example.com', 1),

('Binu', 'Kumar', 'Neurologist',
 '9876500002', 'binu@example.com', 2),

('Meera', 'Nair', 'Pediatrician',
 '9876500003', 'meera@example.com', 3);


-- =========================================================
-- 9. INSERT APPOINTMENT DATA
-- =========================================================

INSERT INTO appointment
(patient_id, doctor_id,
 appointment_date, appointment_time,
 status, reason)
VALUES
(1, 1, '2026-09-10', '10:00:00',
 'Scheduled', 'Regular checkup'),

(2, 2, '2026-09-11', '11:00:00',
 'Scheduled', 'Headache'),

(3, 3, '2026-09-12', '09:30:00',
 'Completed', 'General consultation');


-- =========================================================
-- 10. DISPLAY ALL TABLES
-- =========================================================

SELECT * FROM department;

SELECT * FROM patient;

SELECT * FROM doctor;

SELECT * FROM appointment;


-- =========================================================
-- 11. DATA CLEANING - CHECK NULL VALUES
-- =========================================================

SELECT *
FROM patient
WHERE date_of_birth IS NULL
   OR gender IS NULL
   OR email IS NULL
   OR address IS NULL;


SELECT *
FROM doctor
WHERE phone IS NULL
   OR email IS NULL;


SELECT *
FROM appointment
WHERE reason IS NULL;


-- =========================================================
-- 12. BASIC WHERE QUERIES
-- =========================================================

-- Find male patients
SELECT *
FROM patient
WHERE gender = 'Male';


-- Find female patients
SELECT *
FROM patient
WHERE gender = 'Female';


-- Find scheduled appointments
SELECT *
FROM appointment
WHERE status = 'Scheduled';


-- Find completed appointments
SELECT *
FROM appointment
WHERE status = 'Completed';


-- =========================================================
-- 13. ORDER BY QUERIES
-- =========================================================

-- Sort patients by first name
SELECT *
FROM patient
ORDER BY first_name ASC;


-- Sort doctors alphabetically
SELECT *
FROM doctor
ORDER BY first_name ASC;


-- Sort appointments by date
SELECT *
FROM appointment
ORDER BY appointment_date ASC;


-- =========================================================
-- 14. COUNT AGGREGATE FUNCTIONS
-- =========================================================

-- Total number of patients
SELECT COUNT(*) AS total_patients
FROM patient;


-- Total number of doctors
SELECT COUNT(*) AS total_doctors
FROM doctor;


-- Total number of departments
SELECT COUNT(*) AS total_departments
FROM department;


-- Total number of appointments
SELECT COUNT(*) AS total_appointments
FROM appointment;


-- =========================================================
-- 15. COUNT WITH WHERE
-- =========================================================

-- Number of male patients
SELECT COUNT(*) AS male_patients
FROM patient
WHERE gender = 'Male';


-- Number of female patients
SELECT COUNT(*) AS female_patients
FROM patient
WHERE gender = 'Female';


-- Number of scheduled appointments
SELECT COUNT(*) AS scheduled_appointments
FROM appointment
WHERE status = 'Scheduled';


-- =========================================================
-- 16. GROUP BY
-- =========================================================

-- Number of patients according to gender
SELECT gender, COUNT(*) AS total
FROM patient
GROUP BY gender;


-- Number of appointments according to status
SELECT status, COUNT(*) AS total
FROM appointment
GROUP BY status;


-- =========================================================
-- 17. MIN AND MAX
-- =========================================================

-- Earliest appointment
SELECT MIN(appointment_date) AS earliest_appointment
FROM appointment;


-- Latest appointment
SELECT MAX(appointment_date) AS latest_appointment
FROM appointment;


-- =========================================================
-- 18. JOIN QUERY
-- =========================================================

SELECT
    p.first_name AS patient_first_name,
    p.last_name AS patient_last_name,
    d.first_name AS doctor_first_name,
    d.last_name AS doctor_last_name,
    a.appointment_date,
    a.appointment_time,
    a.status
FROM appointment a
JOIN patient p
    ON a.patient_id = p.patient_id
JOIN doctor d
    ON a.doctor_id = d.doctor_id;


-- =========================================================
-- 19. JOIN DEPARTMENT AND DOCTOR
-- =========================================================

SELECT
    d.first_name AS doctor_first_name,
    d.last_name AS doctor_last_name,
    d.specialization,
    dept.department_name,
    dept.location
FROM doctor d
JOIN department dept
    ON d.department_id = dept.department_id;


-- =========================================================
-- 20. COMPLETE APPOINTMENT REPORT
-- =========================================================

SELECT
    a.appointment_id,
    p.first_name AS patient_name,
    d.first_name AS doctor_name,
    dept.department_name,
    a.appointment_date,
    a.appointment_time,
    a.status,
    a.reason
FROM appointment a
JOIN patient p
    ON a.patient_id = p.patient_id
JOIN doctor d
    ON a.doctor_id = d.doctor_id
JOIN department dept
    ON d.department_id = dept.department_id;