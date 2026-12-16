-- Alternative state: Cobalt Health has paid both of its open invoices in full.
INSERT INTO payments (invoice_id, amount)
SELECT i.invoice_id, i.total - i.amount_paid FROM invoices i JOIN projects p ON p.project_code = i.project_code
JOIN clients c ON c.client_id = p.client_id WHERE c.client_name = 'Cobalt Health' AND i.status = 'ISSUED' ORDER BY i.invoice_id;
INSERT INTO audit_log (entity, entity_id, action)
SELECT 'INVOICE', i.invoice_id::text, 'PAID' FROM invoices i JOIN projects p ON p.project_code = i.project_code
JOIN clients c ON c.client_id = p.client_id WHERE c.client_name = 'Cobalt Health' AND i.status = 'ISSUED' ORDER BY i.invoice_id;
UPDATE invoices i SET amount_paid = i.total, status = 'PAID' FROM projects p, clients c
WHERE p.project_code = i.project_code AND c.client_id = p.client_id AND c.client_name = 'Cobalt Health' AND i.status = 'ISSUED';
UPDATE clients SET balance = 0 WHERE client_name = 'Cobalt Health';
