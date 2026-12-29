-- Mock data only: invented names and obviously fake phone numbers.
-- The tables are new, so ids start at 1 and follow the order below.

INSERT INTO technicians (name) VALUES ('Ravi'), ('Salma'), ('Joseph');

INSERT INTO slots (id, label, start_time, end_time) VALUES
    (1, '9-11', '09:00', '11:00'),
    (2, '11-1', '11:00', '13:00'),
    (3, '2-4',  '14:00', '16:00'),
    (4, '4-6',  '16:00', '18:00');

-- Customers 1 to 10 have a visit tomorrow. Customers 11 to 14 are waiting.
INSERT INTO customers (name, phone, address) VALUES
    ('Asha Verma',    '+91 00000 00001', '12 Mock Street'),
    ('Imran Khan',    '+91 00000 00002', '34 Sample Road'),
    ('Priya Nair',    '+91 00000 00003', '56 Test Nagar'),
    ('Rahul Gupta',   '+91 00000 00004', '78 Demo Colony'),
    ('Meena Iyer',    '+91 00000 00005', '90 Example Lane'),
    ('Karan Singh',   '+91 00000 00006', '11 Mock Street'),
    ('Fatima Sheikh', '+91 00000 00007', '22 Sample Road'),
    ('Deepak Joshi',  '+91 00000 00008', '33 Test Nagar'),
    ('Lakshmi Rao',   '+91 00000 00009', '44 Demo Colony'),
    ('Vikram Patel',  '+91 00000 00010', '55 Example Lane'),
    ('Neha Kulkarni', '+91 00000 00011', '66 Mock Street'),
    ('Arjun Das',     '+91 00000 00012', '77 Sample Road'),
    ('Sunita Yadav',  '+91 00000 00013', '88 Test Nagar'),
    ('Thomas Mathew', '+91 00000 00014', '99 Demo Colony');

INSERT INTO visits (customer_id, visit_date, appliance) VALUES
    (1,  CURRENT_DATE + 1, 'fridge'),
    (2,  CURRENT_DATE + 1, 'washing machine'),
    (3,  CURRENT_DATE + 1, 'air conditioner'),
    (4,  CURRENT_DATE + 1, 'microwave'),
    (5,  CURRENT_DATE + 1, 'fridge'),
    (6,  CURRENT_DATE + 1, 'geyser'),
    (7,  CURRENT_DATE + 1, 'washing machine'),
    (8,  CURRENT_DATE + 1, 'fridge'),
    (9,  CURRENT_DATE + 1, 'air conditioner'),
    (10, CURRENT_DATE + 1, 'microwave');

-- 9-11 and 11-1 are full. 2-4 and 4-6 have one free place each.
INSERT INTO schedule (visit_id, technician_id, visit_date, slot_id, reason) VALUES
    (1,  1, CURRENT_DATE + 1, 1, 'Original booking'),
    (2,  2, CURRENT_DATE + 1, 1, 'Original booking'),
    (3,  3, CURRENT_DATE + 1, 1, 'Original booking'),
    (4,  1, CURRENT_DATE + 1, 2, 'Original booking'),
    (5,  2, CURRENT_DATE + 1, 2, 'Original booking'),
    (6,  3, CURRENT_DATE + 1, 2, 'Original booking'),
    (7,  1, CURRENT_DATE + 1, 3, 'Original booking'),
    (8,  2, CURRENT_DATE + 1, 3, 'Original booking'),
    (9,  1, CURRENT_DATE + 1, 4, 'Original booking'),
    (10, 3, CURRENT_DATE + 1, 4, 'Original booking');

INSERT INTO waiting_list (customer_id, appliance, preferred_slot_id) VALUES
    (11, 'fridge',          1),
    (12, 'washing machine', NULL),
    (13, 'air conditioner', 3),
    (14, 'geyser',          NULL);
