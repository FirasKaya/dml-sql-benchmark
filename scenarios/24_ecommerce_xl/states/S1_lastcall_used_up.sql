-- Alternative state: coupon LASTCALL has no use left.
UPDATE coupons SET used_count = max_uses WHERE coupon_code = 'LASTCALL';
