-- State S2 (exact stock): stock equals the quantity of several requests (laptop 2, headphones 3).
UPDATE products SET stock = 2 WHERE sku = 'LAPTOP-M3';
UPDATE products SET stock = 3 WHERE sku = 'HEADPHONE-P2';
