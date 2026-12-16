-- Scenario 20: Project Operations (budget review, archiving, tasks and invoices)
-- Schema Definition (this file is shown to the model; source and design: build_family.py)

DROP TABLE IF EXISTS invoices CASCADE;
DROP TABLE IF EXISTS tasks CASCADE;
DROP TABLE IF EXISTS projects CASCADE;
DROP TABLE IF EXISTS clients CASCADE;

CREATE TABLE clients (
    client_id    INT PRIMARY KEY,
    client_name  VARCHAR(30) UNIQUE NOT NULL
);

CREATE TABLE projects (
    code       VARCHAR(10) PRIMARY KEY,
    client_id  INT NOT NULL REFERENCES clients (client_id),
    budget     NUMERIC(10, 2) NOT NULL,
    spent      NUMERIC(10, 2) NOT NULL,
    status     VARCHAR(10) NOT NULL CHECK (status IN ('DRAFT', 'ACTIVE', 'AT_RISK', 'ARCHIVED'))
);

CREATE TABLE tasks (
    task_id       SERIAL PRIMARY KEY,           -- assigned automatically
    project_code  VARCHAR(10) NOT NULL REFERENCES projects (code),
    title         VARCHAR(40) NOT NULL,
    hours         INT NOT NULL,
    done          BOOLEAN NOT NULL
);

CREATE TABLE invoices (
    invoice_no    VARCHAR(10) PRIMARY KEY,
    project_code  VARCHAR(10) NOT NULL REFERENCES projects (code),
    amount        NUMERIC(10, 2) NOT NULL,
    status        VARCHAR(10) NOT NULL CHECK (status IN ('DRAFT', 'ISSUED', 'PAID'))
);
