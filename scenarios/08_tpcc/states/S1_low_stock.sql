-- State S1 (low stock): every stock row has 9 units, so every order line takes the refill branch
-- (s_quantity < ol_quantity + 10, new s_quantity = s_quantity - ol_quantity + 91).
UPDATE stock SET s_quantity = 9;
