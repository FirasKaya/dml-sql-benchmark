-- Alternative state: one more desk arrived (two desks on hand).
UPDATE inventory SET on_hand = 2 WHERE sku = 'DESK';
