-- Alternative state: Mehmet Oz has already paid 20.00 this year.
INSERT INTO payments (customer_id, district_id, amount) VALUES (2, 1, 20.00);
UPDATE customers SET balance = balance - 20.00, ytd_payment = ytd_payment + 20.00, payment_cnt = payment_cnt + 1 WHERE customer_id = 2;
UPDATE districts SET ytd = ytd + 20.00 WHERE district_id = 1;
