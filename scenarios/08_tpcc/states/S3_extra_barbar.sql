-- State S3 (fourth 'BARBAR'): a new customer 5 'BEN BARBAR' in district (1, 1), with the usual initial
-- payment of 10.00. Sorted by c_first the matches are ADAM, BEN, MIA, ZOE, so a payment by last name
-- 'BARBAR' must now go to position ceil(4/2) = 2, i.e. BEN (customer 5), not MIA (customer 3).
INSERT INTO customer (c_id, c_d_id, c_w_id, c_first, c_middle, c_last, c_credit, c_credit_lim, c_discount,
                      c_balance, c_ytd_payment, c_payment_cnt, c_delivery_cnt)
VALUES (5, 1, 1, 'BEN', 'OE', 'BARBAR', 'GC', 50000.00, 0.0500, -10.00, 10.00, 1, 0);
INSERT INTO history (h_c_id, h_c_d_id, h_c_w_id, h_d_id, h_w_id, h_date, h_amount, h_data)
VALUES (5, 1, 1, 1, 1, '2026-01-01 09:00:00', 10.00, 'Ankara    Cankaya');
UPDATE district SET d_ytd = d_ytd + 10.00 WHERE d_w_id = 1 AND d_id = 1;
UPDATE warehouse SET w_ytd = w_ytd + 10.00 WHERE w_id = 1;
