-- Hospital Booking System with Patient Passport
-- Database Schema

CREATE DATABASE IF NOT EXISTS hospital_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE hospital_system;

-- Hospitals table
CREATE TABLE IF NOT EXISTS hospitals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    address TEXT NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(150) UNIQUE,
    specialties TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Users table (patients, doctors, admins)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    role ENUM('patient', 'doctor', 'admin') NOT NULL DEFAULT 'patient',
    phone VARCHAR(20),
    date_of_birth DATE,
    gender ENUM('Male', 'Female', 'Other'),
    address TEXT,
    patient_id VARCHAR(20) UNIQUE,
    hospital_id INT NULL,
    specialty VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE SET NULL
);

-- Appointments table
CREATE TABLE IF NOT EXISTS appointments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    hospital_id INT NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time TIME NOT NULL,
    reason TEXT,
    status ENUM('pending', 'confirmed', 'completed', 'cancelled') DEFAULT 'pending',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
);

-- Medical records table (Patient Passport core)
CREATE TABLE IF NOT EXISTS medical_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    doctor_id INT NOT NULL,
    hospital_id INT NOT NULL,
    appointment_id INT NULL,
    record_type ENUM('diagnosis', 'prescription', 'lab_result', 'imaging', 'surgery', 'allergy', 'vaccination', 'note') NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    encrypted_details LONGTEXT,
    attachments TEXT,
    record_date DATE NOT NULL,
    is_sensitive BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (doctor_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE,
    FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE SET NULL
);

-- Patient Passport sharing permissions
CREATE TABLE IF NOT EXISTS passport_permissions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    hospital_id INT NOT NULL,
    granted_by INT NOT NULL,
    access_level ENUM('view_basic', 'view_full', 'view_sensitive') DEFAULT 'view_basic',
    expires_at DATETIME NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE,
    FOREIGN KEY (granted_by) REFERENCES users(id) ON DELETE CASCADE
);

-- Passport access log (audit trail)
CREATE TABLE IF NOT EXISTS passport_access_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    patient_id INT NOT NULL,
    accessed_by INT NOT NULL,
    hospital_id INT NOT NULL,
    action VARCHAR(100) NOT NULL,
    accessed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address VARCHAR(45),
    FOREIGN KEY (patient_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (accessed_by) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (hospital_id) REFERENCES hospitals(id) ON DELETE CASCADE
);

-- Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Sample hospitals
INSERT IGNORE INTO hospitals (id, name, address, phone, email, specialties) VALUES
(1, 'City General Hospital', '123 Main Street, London, E1 1AA', '+44 20 1234 5678', 'info@citygeneral.nhs.uk', 'General Medicine, Surgery, Cardiology, Orthopedics'),
(2, 'St. Mary Medical Centre', '456 Park Avenue, Manchester, M1 2BB', '+44 161 234 5678', 'contact@stmary.nhs.uk', 'Neurology, Oncology, Pediatrics, Dermatology'),
(3, 'Royal Victoria Hospital', '789 Queen Road, Birmingham, B1 3CC', '+44 121 345 6789', 'admin@royalvictoria.nhs.uk', 'Emergency, Trauma, Respiratory, Endocrinology');

-- Sample admin user (password: Admin@123)
INSERT IGNORE INTO users (id, full_name, email, password_hash, role, patient_id) VALUES
(1, 'System Administrator', 'admin@hospital.com', 'pbkdf2:sha256:600000$admin$8c6976e5b5410415bde908bd4dee15dfb167a9c873fc4bb8a81f6f2ab448a918', 'admin', NULL);
