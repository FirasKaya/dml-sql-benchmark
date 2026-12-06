-- Alternative state: ER-MON-NIGHT needs no doctor on call (minimum 0).
UPDATE shifts SET min_on_call = 0 WHERE shift_id = 3;
