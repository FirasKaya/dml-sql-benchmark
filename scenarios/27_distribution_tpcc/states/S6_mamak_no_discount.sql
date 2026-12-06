-- Alternative state: the pharmacies of Mamak (Ankara, region 3) lost their discount; new Mamak orders are
-- totalled without it.
UPDATE pharmacies SET discount = 0 WHERE centre_id = 1 AND region_id = 3;
