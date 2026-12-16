-- Alternative state: CARD-MON-NIGHT is full (three doctors on call, its maximum).
UPDATE assignments SET on_call = TRUE WHERE shift_id = 1 AND doctor_id = 3;
