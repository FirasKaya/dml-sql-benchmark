-- Alternative state: invoice INV-2 of P-GAMMA has been paid.
UPDATE invoices SET status = 'PAID' WHERE invoice_no = 'INV-2';
