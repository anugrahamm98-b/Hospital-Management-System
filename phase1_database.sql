-- ==========================================
-- HOSPITAL MANAGEMENT SYSTEM
-- PHASE 1
-- DATA MODELLING AND DATASET DESIGN
-- ==========================================

CREATE DATABASE IF NOT EXISTS hospital_management;

USE hospital_management;



CREATE TABLE department (
    department_id INT PRIMARY KEY AUTO_INCREMENT,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    location VARCHAR(100)
);



CREATE TABLE patient (
    patient_id INT PRIMARY KEY AUTO_INCREMENT,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    date_of_birth DATE,
    gender VARCHAR(20),
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(100) UNIQUE,
    address VARCHAR(255)
);



CREATE TABLE doctor (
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



CREATE TABLE appointment (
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



INSERT INTO department
(department_name, location)
VALUES
('Cardiology', 'Block A'),
('Neurology', 'Block B'),
('Pediatrics', 'Block C'),
('General Medicine', 'Block D');



INSERT INTO patient
(first_name, last_name, date_of_birth, gender, phone, email, address)
VALUES
('Rahul', 'Kumar', '2000-05-12', 'Male',
 '9876543210', 'rahul@example.com', 'Kochi'),

('Anjali', 'Nair', '1999-08-20', 'Female',
 '9876543211', 'anjali@example.com', 'Kozhikode'),

('Arjun', 'Das', '2001-02-15', 'Male',
 '9876543212', 'arjun@example.com', 'Thrissur');



 INSERT INTO doctor
(first_name, last_name, specialization,
 phone, email, department_id)
VALUES
('Anu', 'Sharma', 'Cardiologist',
 '9876500001', 'anu@example.com', 1),

('Binu', 'Kumar', 'Neurologist',
 '9876500002', 'binu@example.com', 2),

('Meera', 'Nair', 'Pediatrician',
 '9876500003', 'meera@example.com', 3);
 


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