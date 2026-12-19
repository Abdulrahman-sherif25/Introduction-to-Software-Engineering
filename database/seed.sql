INSERT INTO users (id, full_name, email, password_hash, role) VALUES (1, 'System Admin', 'admin@test.com', 'seed-password', 'admin');
INSERT INTO users (id, full_name, email, password_hash, role) VALUES (2, 'Test Student', 'student@test.com', 'seed-password', 'student');

INSERT INTO student_profiles (user_id, student_number, program, level) VALUES (2, '20230001', 'Software Engineering', '3');

INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (1, 'CSAI 201', 'Data Structures', 'Core data structures including lists, stacks, queues, trees and graphs.', 3, 1);
INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (2, 'CSAI 203', 'Software Engineering', 'Software process models, requirements, design, testing and teamwork.', 3, 1);
INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (3, 'CSAI 210', 'Database Systems', 'Relational databases, SQL, normalization and transaction basics.', 3, 1);
INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (4, 'CSAI 220', 'Operating Systems', 'Processes, threads, memory management, scheduling and file systems.', 3, 1);
INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (5, 'MATH 205', 'Discrete Mathematics', 'Logic, sets, relations, functions, graphs and counting methods.', 3, 1);
INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (6, 'CSAI 230', 'Computer Networks', 'Network layers, protocols, addressing, routing and basic security.', 3, 1);
INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (7, 'CSAI 240', 'Web Development', 'Building web applications with HTML, CSS, Python and databases.', 3, 1);
INSERT INTO courses (id, code, title, description, credit_hours, is_active) VALUES (8, 'CSAI 250', 'Artificial Intelligence', 'Search, knowledge representation, reasoning and machine learning basics.', 4, 1);

INSERT INTO prerequisites (course_id, prerequisite_course_id) VALUES (2, 1);
INSERT INTO prerequisites (course_id, prerequisite_course_id) VALUES (7, 2);

INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (1, 1, '01', 'Fall 2026', 30, 'B201');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (2, 1, '02', 'Fall 2026', 30, 'B202');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (3, 2, '01', 'Fall 2026', 35, 'A101');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (4, 3, '01', 'Fall 2026', 25, 'Lab 1');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (5, 3, '02', 'Fall 2026', 25, 'Lab 1');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (6, 4, '01', 'Fall 2026', 30, 'C301');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (7, 5, '01', 'Fall 2026', 40, 'D102');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (8, 6, '01', 'Fall 2026', 30, 'B105');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (9, 7, '01', 'Fall 2026', 30, 'Lab 2');
INSERT INTO sections (id, course_id, section_code, semester, capacity, room) VALUES (10, 8, '01', 'Fall 2026', 35, 'A202');

INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (1, 'Monday', '09:00', '10:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (2, 'Tuesday', '11:00', '12:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (3, 'Monday', '11:00', '12:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (4, 'Wednesday', '09:00', '10:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (5, 'Thursday', '09:00', '10:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (6, 'Tuesday', '09:00', '10:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (7, 'Monday', '08:00', '09:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (8, 'Wednesday', '13:00', '14:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (9, 'Thursday', '13:00', '14:30');
INSERT INTO meetings (section_id, day, start_time, end_time) VALUES (10, 'Friday', '10:00', '11:30');
