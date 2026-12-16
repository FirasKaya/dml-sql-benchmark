-- Alternative state: the 'BC' pharmacies 42 of Mamak (Ankara) and 88 of Buca (Izmir) have good credit again, so a
-- payment no longer writes into their data.
UPDATE pharmacies SET credit = 'GC'
WHERE (centre_id, region_id, pharmacy_id) IN ((1, 3, 42), (2, 4, 88));
