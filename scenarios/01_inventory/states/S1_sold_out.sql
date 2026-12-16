-- State S1 (sold out): every product has zero stock, so every purchase is infeasible.
UPDATE products SET stock = 0;
