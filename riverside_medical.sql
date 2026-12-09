CREATE TABLE patients (
    patient_id VARCHAR(255) PRIMARY KEY ,
    first_name VARCHAR(255) NOT NULL,
  	middle_name VARCHAR(255),
    last_name VARCHAR(255) NOT NULL,
    date_of_birth date,
  	gender VARCHAR(20) CHECK (gender IN ('MALE', 'FEMALE')),
    phone VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    address VARCHAR(255),
    registration_date NOT NULL DEFAULT CURRENT_TIMESTAMP
);



CREATE TABLE staffs (
    staff_id VARCHAR(255) PRIMARY KEY,
    first_name VARCHAR(255) NOT NULL,
    middle_name VARCHAR(255),
    last_name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(255) UNIQUE NOT NULL,
    date_of_birth DATE,
  	gender VARCHAR(20) CHECK (gender IN ('MALE', 'FEMALE')),
    employment_date DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);


CREATE TABLE roles (
    role_id VARCHAR(255) PRIMARY KEY,
    role_name VARCHAR(255) UNIQUE NOT NULL,
    description VARCHAR(255)
);

CREATE TABLE staff_roles (
    staff_id VARCHAR(255) NOT NULL,
    role_id VARCHAR(255) NOT NULL,
  	added_on DATE NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (staff_id, role_id),

    FOREIGN KEY (staff_id) REFERENCES staffs(staff_id),
    FOREIGN KEY (role_id) REFERENCES roles(role_id)
);


CREATE TABLE services (
    service_id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL,
    description VARCHAR(255),
    fee FLOAT NOT NULL CHECK (fee >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    added_on NOT NULL DEFAULT CURRENT_TIMESTAMP
);


CREATE TABLE service_providers(
  service_id VARCHAR(255) NOT NULL,
  staff_id VARCHAR(255) NOT NULL,
  PRIMARY KEY(service_id,staff_id),
  FOREIGN KEY (service_id) REFERENCES services(service_id),
  FOREIGN KEY (staff_id) REFERENCES staffs(staff_id));


CREATE TABLE appointments (
    appointment_id VARCHAR(255) PRIMARY KEY,
    patient_id VARCHAR(255) NOT NULL,
    staff_id VARCHAR(255) NOT NULL,
    service_id VARCHAR(255) NOT NULL,
    appointment_date DATE NOT NULL,
    appointment_time VARCHAR(5) NOT NULL DEFAULT '09:00',
    status VARCHAR(50) NOT NULL DEFAULT 'Scheduled',
    reason_for_visit TEXT NOT NULL,
    outcome TEXT,
    administrative_notes TEXT,
    follow_up_required BOOLEAN NOT NULL DEFAULT FALSE,
    previous_appointment_id VARCHAR(255),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    next_appointment_date DATETIME,

    FOREIGN KEY (patient_id) REFERENCES patients(patient_id),
    FOREIGN KEY (staff_id) REFERENCES staffs(staff_id),
    FOREIGN KEY (service_id) REFERENCES services(service_id),
    FOREIGN KEY (previous_appointment_id)
        REFERENCES appointments(appointment_id),
    CHECK (status IN (
        'Scheduled',
        'Confirmed',
        'Completed',
        'Cancelled',
        'No-show'
    )),
    CHECK (appointment_time GLOB '[0-2][0-9]:[0-5][0-9]'),
    CHECK (previous_appointment_id IS NULL OR previous_appointment_id != appointment_id)
);

CREATE INDEX IF NOT EXISTS idx_patients_name ON patients (last_name, first_name);
CREATE INDEX IF NOT EXISTS idx_staffs_name ON staffs (last_name, first_name);
CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments (patient_id);
CREATE INDEX IF NOT EXISTS idx_appointments_staff_date_time ON appointments (staff_id, appointment_date, appointment_time);
CREATE INDEX IF NOT EXISTS idx_appointments_service ON appointments (service_id);
CREATE INDEX IF NOT EXISTS idx_appointments_date_status ON appointments (appointment_date, status);



CREATE TABLE user_admin (
    user_admin_id VARCHAR(255) PRIMARY KEY,
  	first_name VARCHAR(255) NOT NULL,
  	middle_name VARCHAR(255),
  	last_name VARCHAR(255) NOT NULL,
    username VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);




INSERT INTO patients
(patient_id, first_name, middle_name, last_name, date_of_birth, gender, phone, email, address)
VALUES
('PAT001', 'John', 'Michael', 'Smith', '1990-05-12', 'MALE', '0812345001', 'john.smith@email.com', 'Bangkok'),
('PAT002', 'Emma', NULL, 'Wilson', '1985-08-23', 'FEMALE', '0812345002', 'emma.wilson@email.com', 'Nonthaburi'),
('PAT003', 'David', 'James', 'Brown', '1978-11-15', 'MALE', '0812345003', 'david.brown@email.com', 'Bangkok'),
('PAT004', 'Sophia', NULL, 'Taylor', '1995-02-09', 'FEMALE', '0812345004', 'sophia.taylor@email.com', 'Pathum Thani'),
('PAT005', 'Michael', 'Robert', 'Davis', '1965-07-30', 'MALE', '0812345005', 'michael.davis@email.com', 'Bangkok'),
('PAT006', 'Olivia', NULL, 'Martin', '2000-12-18', 'FEMALE', '0812345006', 'olivia.martin@email.com', 'Samut Prakan'),
('PAT007', 'William', 'Thomas', 'Anderson', '1988-04-25', 'MALE', '0812345007', 'william.anderson@email.com', 'Bangkok');



INSERT INTO staffs
(staff_id, first_name, middle_name, last_name, email, phone, date_of_birth, gender, employment_date)
VALUES
('STF001', 'James', 'Robert', 'Wilson', 'james.wilson@riverside.com', '0891111001', '1975-03-15', 'MALE', '2015-06-01'),
('STF002', 'Sarah', NULL, 'Johnson', 'sarah.johnson@riverside.com', '0891111002', '1982-07-20', 'FEMALE', '2017-02-15'),
('STF003', 'Robert', 'James', 'Taylor', 'robert.taylor@riverside.com', '0891111003', '1979-09-10', 'MALE', '2018-04-01'),
('STF004', 'Emily', NULL, 'Clark', 'emily.clark@riverside.com', '0891111004', '1988-01-25', 'FEMALE', '2019-08-12'),
('STF005', 'Daniel', 'Mark', 'Lewis', 'daniel.lewis@riverside.com', '0891111005', '1972-11-05', 'MALE', '2014-03-10'),
('STF006', 'Jessica', NULL, 'Hall', 'jessica.hall@riverside.com', '0891111006', '1985-06-17', 'FEMALE', '2020-01-20'),
('STF007', 'Christopher', 'John', 'White', 'christopher.white@riverside.com', '0891111007', '1990-10-30', 'MALE', '2021-05-03');



INSERT INTO roles
(role_id, role_name, description)
VALUES
('ROL001', 'Physician', 'Medical doctor responsible for diagnosing and treating patients'),
('ROL002', 'Cardiologist', 'Specialist in heart and cardiovascular diseases'),
('ROL003', 'Dermatologist', 'Specialist in skin, hair and nail conditions'),
('ROL004', 'Neurologist', 'Specialist in disorders of the nervous system'),
('ROL005', 'Nurse', 'Healthcare professional providing patient care'),
('ROL006', 'Radiologist', 'Specialist in medical imaging and interpretation'),
('ROL007', 'General Practitioner', 'Doctor providing general primary healthcare');



INSERT INTO staff_roles (staff_id, role_id)
VALUES
('STF001', 'ROL001'),
('STF001', 'ROL002'),
('STF002', 'ROL001'),
('STF002', 'ROL003'),
('STF003', 'ROL001'),
('STF003', 'ROL004'),
('STF004', 'ROL005'),
('STF005', 'ROL001'),
('STF005', 'ROL006'),
('STF006', 'ROL005'),
('STF007', 'ROL001'),
('STF007', 'ROL007'),
('STF002', 'ROL007'),
('STF003', 'ROL007'),
('STF005', 'ROL007'),
('STF001', 'ROL007');




INSERT INTO services
(service_id, name, description, fee, is_active)
VALUES
('SER001', 'General Consultation', 'General medical examination and consultation', 500.00, TRUE),
('SER002', 'Cardiology Consultation', 'Heart health assessment and consultation', 1200.00, TRUE),
('SER003', 'Skin Consultation', 'Diagnosis and treatment of skin conditions', 900.00, TRUE),
('SER004', 'Neurology Consultation', 'Assessment of nervous system conditions', 1500.00, TRUE),
('SER005', 'Nursing Care', 'Basic nursing care and patient monitoring', 400.00, TRUE),
('SER006', 'X-Ray Imaging', 'Medical imaging and radiological examination', 800.00, TRUE),
('SER007', 'Health Checkup', 'Routine physical examination and health screening', 1000.00, TRUE);




INSERT INTO service_providers (service_id, staff_id)
VALUES
('SER001', 'STF001'),
('SER001', 'STF002'),
('SER001', 'STF005'),
('SER001', 'STF007'),
('SER002', 'STF001'),
('SER002', 'STF002'),
('SER003', 'STF002'),
('SER003', 'STF003'),
('SER004', 'STF003'),
('SER004', 'STF005'),
('SER005', 'STF004'),
('SER005', 'STF006'),
('SER006', 'STF005'),
('SER006', 'STF007'),
('SER007', 'STF001'),
('SER007', 'STF007');



INSERT INTO appointments
(appointment_id, patient_id, staff_id, service_id,
 appointment_date, appointment_time, status, reason_for_visit, outcome,
 administrative_notes, follow_up_required, previous_appointment_id, next_appointment_date)
VALUES

('APT001', 'PAT001', 'STF001', 'SER002',
 '2026-11-20', '09:00', 'Completed',
 'Chest pain and occasional shortness of breath',
 'Referred for further cardiovascular examination',
 'ECG printout filed; patient advised to fast before follow-up.',
 TRUE, NULL, '2026-12-10'),

('APT002', 'PAT002', 'STF002', 'SER003',
 '2026-11-22', '10:30', 'Completed',
 'Persistent skin irritation and rash',
 'Diagnosed with mild dermatitis',
 'Topical cream leaflet provided at reception.',
 FALSE, NULL, NULL),

('APT003', 'PAT003', 'STF003', 'SER004',
 '2026-12-08', '11:00', 'Scheduled',
 'Frequent headaches and dizziness',
 NULL,
 'Patient requested morning slot.',
 FALSE, NULL, NULL),

('APT004', 'PAT004', 'STF004', 'SER005',
 '2026-12-09', '13:30', 'Confirmed',
 'Routine nursing assessment',
 NULL,
 'SMS reminder confirmed.',
 FALSE, NULL, NULL),

('APT005', 'PAT005', 'STF005', 'SER006',
 '2026-11-25', '14:00', 'Completed',
 'Doctor requested chest X-ray',
 'X-ray completed and report prepared',
 'Imaging uploaded to clinic archive.',
 FALSE, NULL, NULL),

('APT006', 'PAT006', 'STF007', 'SER007',
 '2026-12-12', '15:30', 'Scheduled',
 'Annual health checkup',
 NULL,
 'Bring previous blood test results.',
 FALSE, NULL, NULL),

('APT007', 'PAT001', 'STF001', 'SER002',
 '2026-12-10', '09:30', 'Scheduled',
 'Follow-up cardiovascular consultation',
 NULL,
 'Linked to APT001 cardiovascular referral.',
 FALSE, 'APT001', NULL);



INSERT INTO user_admin
(user_admin_id, first_name, middle_name, last_name, username, password_hash, email)
VALUES
('ADM001', 'Alex', NULL, 'Morgan', 'alex.morgan', 'PLACEHOLDER_HASH_001', 'alex@riverside.com'),
('ADM002', 'Lisa', 'Marie', 'Scott', 'lisa.scott', 'PLACEHOLDER_HASH_002', 'lisa@riverside.com'),
('ADM003', 'Mark', NULL, 'Evans', 'mark.evans', 'PLACEHOLDER_HASH_003', 'mark@riverside.com'),
('ADM004', 'Anna', 'Rose', 'Green', 'anna.green', 'PLACEHOLDER_HASH_004', 'anna@riverside.com'),
('ADM005', 'Peter', NULL, 'Adams', 'peter.adams', 'PLACEHOLDER_HASH_005', 'peter@riverside.com'),
('ADM006', 'Rachel', 'Jane', 'Baker', 'rachel.baker', 'PLACEHOLDER_HASH_006', 'rachel@riverside.com'),
('ADM007', 'Kevin', NULL, 'Young', 'kevin.young', 'PLACEHOLDER_HASH_007', 'kevin@riverside.com');




