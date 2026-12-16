-- State S3 (draft with invoices): PRJ-BETA is a DRAFT whose invoices are CANCELLED (no PAID invoice).
UPDATE projects SET status = 'DRAFT' WHERE code = 'PRJ-BETA';
UPDATE invoices SET status = 'CANCELLED' WHERE project_id = 2;
