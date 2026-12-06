-- Scenario 26: Project Portfolio Operations (large data set)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS rate_changes CASCADE;
DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS project_status_history CASCADE;
DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS invoice_lines CASCADE;
DROP TABLE IF EXISTS timesheets CASCADE;
DROP TABLE IF EXISTS invoices CASCADE;
DROP TABLE IF EXISTS tasks CASCADE;
DROP TABLE IF EXISTS project_members CASCADE;
DROP TABLE IF EXISTS projects CASCADE;
DROP TABLE IF EXISTS employees CASCADE;
DROP TABLE IF EXISTS clients CASCADE;

CREATE TABLE clients (
    client_id     INT PRIMARY KEY,
    client_name   VARCHAR(60) NOT NULL UNIQUE,
    status        VARCHAR(10) NOT NULL CHECK (status IN ('ACTIVE', 'ARCHIVED')),
    discount_pct  INT NOT NULL CHECK (discount_pct BETWEEN 0 AND 50),   -- discount on every invoice of the client
    balance       NUMERIC(12, 2) NOT NULL                               -- amount still owed on the client's issued invoices
);

CREATE TABLE employees (
    employee_id  INT PRIMARY KEY,
    email        VARCHAR(60) NOT NULL UNIQUE,
    full_name    VARCHAR(60) NOT NULL,                                  -- not unique
    level        VARCHAR(10) NOT NULL CHECK (level IN ('JUNIOR', 'MID', 'SENIOR', 'PRINCIPAL')),
    hourly_rate  NUMERIC(8, 2) NOT NULL,                                -- current billing rate
    is_manager   BOOLEAN NOT NULL,                                      -- may manage projects
    is_active    BOOLEAN NOT NULL
);

CREATE TABLE projects (
    project_code  VARCHAR(10) PRIMARY KEY,
    name          VARCHAR(60) NOT NULL,
    client_id     INT NOT NULL REFERENCES clients (client_id),
    manager_id    INT NOT NULL REFERENCES employees (employee_id),
    status        VARCHAR(10) NOT NULL
                  CHECK (status IN ('PLANNED', 'ACTIVE', 'AT_RISK', 'ON_HOLD', 'CLOSED', 'ARCHIVED')),
    budget        NUMERIC(12, 2) NOT NULL,
    spent         NUMERIC(12, 2) NOT NULL                               -- amount invoiced so far (before client discount)
);
CREATE INDEX projects_client_idx ON projects (client_id);
CREATE INDEX projects_manager_idx ON projects (manager_id);
CREATE INDEX projects_status_idx ON projects (status);

CREATE TABLE project_members (
    project_code  VARCHAR(10) NOT NULL REFERENCES projects (project_code),
    employee_id   INT NOT NULL REFERENCES employees (employee_id),
    PRIMARY KEY (project_code, employee_id)
);
CREATE INDEX project_members_employee_idx ON project_members (employee_id);

CREATE TABLE tasks (
    task_id         SERIAL PRIMARY KEY,                                 -- assigned automatically
    project_code    VARCHAR(10) NOT NULL REFERENCES projects (project_code),
    title           VARCHAR(60) NOT NULL,
    estimate_hours  NUMERIC(6, 2) NOT NULL,
    assignee_id     INT REFERENCES employees (employee_id),             -- NULL = unassigned
    status          VARCHAR(12) NOT NULL CHECK (status IN ('TODO', 'IN_PROGRESS', 'DONE', 'CANCELLED'))
);
CREATE INDEX tasks_project_idx ON tasks (project_code);
CREATE INDEX tasks_assignee_idx ON tasks (assignee_id);

CREATE TABLE invoices (
    invoice_id    SERIAL PRIMARY KEY,                                   -- assigned automatically
    project_code  VARCHAR(10) NOT NULL REFERENCES projects (project_code),
    period        VARCHAR(7) NOT NULL,                                  -- billed month, 'YYYY-MM'
    status        VARCHAR(10) NOT NULL CHECK (status IN ('DRAFT', 'ISSUED', 'PAID', 'VOID')),
    subtotal      NUMERIC(12, 2) NOT NULL,                              -- sum of the line amounts
    discount      NUMERIC(12, 2) NOT NULL,
    total         NUMERIC(12, 2) NOT NULL,                              -- subtotal - discount
    amount_paid   NUMERIC(12, 2) NOT NULL
);
CREATE INDEX invoices_project_idx ON invoices (project_code);

CREATE TABLE timesheets (
    timesheet_id  SERIAL PRIMARY KEY,                                   -- assigned automatically
    employee_id   INT NOT NULL REFERENCES employees (employee_id),
    task_id       INT NOT NULL REFERENCES tasks (task_id),
    period        VARCHAR(7) NOT NULL,                                  -- month worked, 'YYYY-MM'
    hours         NUMERIC(5, 2) NOT NULL,
    status        VARCHAR(10) NOT NULL CHECK (status IN ('SUBMITTED', 'APPROVED', 'REJECTED', 'BILLED')),
    invoice_id    INT REFERENCES invoices (invoice_id)                  -- set when billed
);
CREATE INDEX timesheets_employee_period_idx ON timesheets (employee_id, period);
CREATE INDEX timesheets_task_idx ON timesheets (task_id);
CREATE INDEX timesheets_invoice_idx ON timesheets (invoice_id);
CREATE INDEX timesheets_period_status_idx ON timesheets (period, status);

CREATE TABLE invoice_lines (
    invoice_id   INT NOT NULL REFERENCES invoices (invoice_id),
    employee_id  INT NOT NULL REFERENCES employees (employee_id),
    hours        NUMERIC(7, 2) NOT NULL,
    rate         NUMERIC(8, 2) NOT NULL,                                -- the employee's rate when invoiced
    amount       NUMERIC(12, 2) NOT NULL,
    PRIMARY KEY (invoice_id, employee_id)
);

CREATE TABLE payments (
    payment_id  SERIAL PRIMARY KEY,
    invoice_id  INT NOT NULL REFERENCES invoices (invoice_id),
    amount      NUMERIC(12, 2) NOT NULL
);
CREATE INDEX payments_invoice_idx ON payments (invoice_id);

CREATE TABLE project_status_history (
    hist_id       SERIAL PRIMARY KEY,
    project_code  VARCHAR(10) NOT NULL,                                 -- no foreign key: kept after a project is deleted
    old_status    VARCHAR(10),                                          -- NULL for the first row of a project
    new_status    VARCHAR(10) NOT NULL
);
CREATE INDEX project_status_history_project_idx ON project_status_history (project_code);

CREATE TABLE audit_log (
    audit_id   SERIAL PRIMARY KEY,
    entity     VARCHAR(10) NOT NULL CHECK (entity IN ('INVOICE', 'CLIENT', 'PROJECT')),
    entity_id  VARCHAR(20) NOT NULL,                                    -- invoice_id, client_id or project_code as text
    action     VARCHAR(12) NOT NULL
);
CREATE INDEX audit_log_entity_idx ON audit_log (entity, entity_id);

CREATE TABLE rate_changes (
    change_id    SERIAL PRIMARY KEY,
    employee_id  INT NOT NULL REFERENCES employees (employee_id),
    old_rate     NUMERIC(8, 2) NOT NULL,
    new_rate     NUMERIC(8, 2) NOT NULL
);
CREATE INDEX rate_changes_employee_idx ON rate_changes (employee_id);
