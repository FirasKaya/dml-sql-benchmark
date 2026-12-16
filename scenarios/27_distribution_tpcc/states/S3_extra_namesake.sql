-- Alternative state: a fifth PRESCALLYBAR pharmacy (no. 301, owner ZEKI) opened in Kecioren (Ankara, region 2) with
-- the usual opening payment of 10.00. Sorted by first name the owners are AYSE, CEM, MERT, SELIN, ZEKI, so a payment
-- by last name now goes to position ceil(5/2) = 3, MERT (no. 118), instead of CEM (no. 240).
INSERT INTO pharmacies (centre_id, region_id, pharmacy_id, first_name, middle_name, last_name, credit, credit_limit,
                        discount, balance, ytd_payment, payment_cnt, delivery_cnt, data)
VALUES (1, 2, 301, 'ZEKI', 'OE', 'PRESCALLYBAR', 'GC', 50000.00, 0.1000, -10.00, 10.00, 1, 0,
        'NEW ACCOUNT OPENED ON DAY 31 BY THE KECIOREN OFFICE');
INSERT INTO payments (pharmacy_id, pharmacy_region_id, pharmacy_centre_id, region_id, centre_id, amount, info)
VALUES (301, 2, 1, 2, 1, 10.00, 'Ankara    Kecioren');
UPDATE regions SET ytd = ytd + 10.00 WHERE centre_id = 1 AND region_id = 2;
UPDATE centres SET ytd = ytd + 10.00 WHERE centre_id = 1;
