-- Alternative state: Elif Demir is a STANDARD customer (no GOLD coupon, single points).
UPDATE customers SET tier = 'STANDARD' WHERE email = 'elif.demir@shop.test';
