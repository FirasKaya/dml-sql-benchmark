-- Alternative state: the last Espresso machine in Izmir is gone (CEN still has 5).
UPDATE inventory SET on_hand = 0 WHERE warehouse_code = 'IZM' AND sku = 'SKU-90001';
