-- Alternative state: CARD-MON-NIGHT has only Dr. Alice Smith on call (at its minimum).
UPDATE assignments SET on_call = FALSE WHERE shift_id = 1 AND doctor_id = 2;
