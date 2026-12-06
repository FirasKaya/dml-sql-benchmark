-- Alternative state: coupon WELCOME10 has already been used.
UPDATE coupons SET used_count = 1 WHERE coupon_code = 'WELCOME10';
