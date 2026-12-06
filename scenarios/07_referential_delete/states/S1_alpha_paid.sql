-- State S1 (paid draft): draft project PRJ-ALPHA already has a PAID invoice.
INSERT INTO invoices (id, project_id, invoice_number, amount, status) VALUES (4, 1, 'INV-2026-004', 5000.00, 'PAID');
