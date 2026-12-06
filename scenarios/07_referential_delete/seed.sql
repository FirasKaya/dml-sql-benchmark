-- Scenario 07: Referential Integrity, Cascading & Soft Delete Governance
-- Baseline Seed Data

INSERT INTO clients (id, name, tier) VALUES
(1, 'Acme Global Corp', 'ENTERPRISE'),
(2, 'Stark Industries', 'ENTERPRISE'),
(3, 'Wayne Enterprises', 'STANDARD'),
(4, 'Cyberdyne Systems', 'STANDARD');

INSERT INTO projects (id, client_id, code, name, budget, status, is_deleted, deleted_at) VALUES
(1, 1, 'PRJ-ALPHA', 'Internal Operations Portal', 25000.00, 'DRAFT', FALSE, NULL),           -- Draft project, 0 invoices (Eligible for deletion)
(2, 1, 'PRJ-BETA', 'Customer Banking Microservice', 120000.00, 'COMPLETED', FALSE, NULL),        -- Critical financial project: Has PAID invoices! Hard delete strictly forbidden!
(3, 2, 'PRJ-GAMMA', 'Clean Energy Grid AI', 350000.00, 'ACTIVE', FALSE, NULL),                  -- Active project with ISSUED invoices
(4, 3, 'PRJ-DELTA', 'Logistics Fleet Tracking', 45000.00, 'DRAFT', FALSE, NULL),                -- Draft project, 0 invoices
(5, 4, 'PRJ-EPSILON', 'Autonomous Robotics Hub', 180000.00, 'ARCHIVED', TRUE, CURRENT_TIMESTAMP - INTERVAL '30 days'); -- Already soft-deleted

INSERT INTO milestones (id, project_id, title, due_date, is_completed) VALUES
(1, 1, 'Architecture Design Document', CURRENT_DATE + INTERVAL '14 days', FALSE),
(2, 1, 'Prototype Demo', CURRENT_DATE + INTERVAL '30 days', FALSE),
(3, 2, 'Core API Delivery', CURRENT_DATE - INTERVAL '60 days', TRUE),
(4, 2, 'Production Deployment', CURRENT_DATE - INTERVAL '15 days', TRUE),
(5, 3, 'Phase 1 Grid Integration', CURRENT_DATE + INTERVAL '45 days', FALSE);

INSERT INTO project_tasks (id, project_id, title, assignee_name, estimated_hours, status) VALUES
(1, 1, 'Setup GitHub CI/CD pipeline', 'Alice Smith', 16, 'TODO'),
(2, 1, 'Draft ER diagram and schema', 'Bob Jones', 24, 'TODO'),
(3, 2, 'Implement OAuth2 authorization', 'Charlie Brown', 40, 'DONE'),
(4, 2, 'Stress testing with Locust', 'Diana Prince', 30, 'DONE'),
(5, 3, 'Train Grid Optimization model', 'Evan Wright', 80, 'IN_PROGRESS'),
(6, 4, 'Define requirements spec', 'Alice Smith', 10, 'TODO');

-- Invoices (Financial Records)
INSERT INTO invoices (id, project_id, invoice_number, amount, status, issued_at) VALUES
(1, 2, 'INV-2026-001', 60000.00, 'PAID', CURRENT_TIMESTAMP - INTERVAL '60 days'),
(2, 2, 'INV-2026-002', 60000.00, 'PAID', CURRENT_TIMESTAMP - INTERVAL '15 days'),
(3, 3, 'INV-2026-003', 100000.00, 'ISSUED', CURRENT_TIMESTAMP - INTERVAL '5 days');

SELECT setval('clients_id_seq', (SELECT MAX(id) FROM clients));
SELECT setval('projects_id_seq', (SELECT MAX(id) FROM projects));
SELECT setval('milestones_id_seq', (SELECT MAX(id) FROM milestones));
SELECT setval('project_tasks_id_seq', (SELECT MAX(id) FROM project_tasks));
SELECT setval('invoices_id_seq', (SELECT MAX(id) FROM invoices));
