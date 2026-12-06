-- Alternative state: roster week 9 (2 to 8 March 2026) is closed; its pending swap and leave requests were rejected.
UPDATE swap_requests r SET status = 'REJECTED'
WHERE r.status = 'PENDING'
  AND EXISTS (SELECT 1 FROM shifts s WHERE s.shift_id IN (r.requester_shift_id, r.partner_shift_id) AND s.week_no = 9);
UPDATE leave_requests SET status = 'REJECTED'
WHERE status = 'PENDING' AND first_day <= DATE '2026-03-08' AND last_day >= DATE '2026-03-02';
UPDATE roster_weeks SET is_closed = TRUE WHERE week_no = 9;
