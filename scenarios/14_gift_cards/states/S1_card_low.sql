-- Alternative state: gift card GC-100 has only 20.00 left.
UPDATE gift_cards SET balance = 20.00 WHERE card_code = 'GC-100';
INSERT INTO card_transactions (card_code, amount, kind) VALUES ('GC-100', -30.00, 'PURCHASE');
