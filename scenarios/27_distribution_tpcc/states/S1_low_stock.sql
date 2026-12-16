-- Alternative state: every stock row holds 9 units, so every order line takes the refill branch
-- (quantity < ordered + 10: new quantity = quantity - ordered + 91).
UPDATE stock SET quantity = 9;
