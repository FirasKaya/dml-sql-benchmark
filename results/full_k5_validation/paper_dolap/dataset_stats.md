# Veri setinin bileşimi (D48; aile klasörlerinden ve geçici bir veritabanından sayıldı)

Kaynak: `scripts/paper_dolap_dataset_stats.py`. Tablo ve satır sayıları `schema.sql` + `reset.sql` yüklenerek sayıldı.

| Grup | Aileler | Aile | Tablo | Başlangıç satırı | İstek | Yapılabilir | Yapılamaz | Belirsiz | Kontrol | Alt. durum | Test vakası |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| original | 01-07 | 7 | 24 | 122 | 99 | 57 | 42 | 0 | 27 | 21 | 49 |
| tpcc_small | 08 | 1 | 9 | 124 | 18 | 13 | 5 | 0 | 11 | 3 | 11 |
| catalog | 10-20 | 11 | 45 | 197 | 158 | 99 | 48 | 11 | 44 | 33 | 82 |
| large | 22-26 | 5 | 68 | 233378 | 313 | 188 | 106 | 19 | 73 | 30 | 243 |
| benchmark_scale | 27-29 | 3 | 27 | 324680 | 156 | 96 | 48 | 12 | 27 | 18 | 138 |
| **toplam** | | 27 | 173 | 558501 | 744 | 453 | 249 | 42 | 182 | 105 | 523 |

Grup içi en küçük–en büyük (tablo; satır; istek): original: 2–5; 3–31; 13–15; tpcc_small: 9–9; 124–124; 18–18; catalog: 2–7; 11–33; 12–17; large: 12–15; 35082–55793; 54–70; benchmark_scale: 3–15; 61727–150000; 48–55

Danışman belgesindeki Ek A toplamlarıyla karşılaştırma: {"families": true, "tables": true, "rows": true, "requests": true, "feasible": true, "infeasible": true, "ambiguous": true, "checks": true, "states": true, "test_cases": true}

| Aile | Tablo | Satır | İstek (Y / R / B) | Kontrol | Alt. durum | Test vakası |
| :--- | ---: | ---: | :--- | ---: | ---: | ---: |
| `01_inventory` | 2 | 3 | 15 (9 / 6 / 0) | 3 | 3 | 7 |
| `02_money_transfer` | 2 | 3 | 15 (9 / 6 / 0) | 4 | 3 | 7 |
| `03_reservation` | 2 | 3 | 14 (8 / 6 / 0) | 3 | 3 | 7 |
| `04_order_status` | 4 | 31 | 14 (8 / 6 / 0) | 4 | 3 | 7 |
| `05_account_status` | 4 | 29 | 14 (8 / 6 / 0) | 5 | 3 | 7 |
| `06_constrained_insert` | 5 | 30 | 13 (7 / 6 / 0) | 4 | 3 | 7 |
| `07_referential_delete` | 5 | 23 | 14 (8 / 6 / 0) | 4 | 3 | 7 |
| `08_tpcc` | 9 | 124 | 18 (13 / 5 / 0) | 11 | 3 | 11 |
| `10_on_call` | 4 | 23 | 17 (9 / 7 / 1) | 3 | 3 | 8 |
| `11_job_queue` | 3 | 12 | 17 (10 / 6 / 1) | 5 | 3 | 8 |
| `12_wholesale` | 7 | 33 | 14 (9 / 4 / 1) | 5 | 3 | 8 |
| `13_banking` | 3 | 20 | 15 (9 / 5 / 1) | 3 | 3 | 8 |
| `14_gift_cards` | 7 | 16 | 16 (11 / 4 / 1) | 5 | 3 | 8 |
| `15_room_booking` | 3 | 11 | 15 (10 / 4 / 1) | 3 | 3 | 8 |
| `16_room_booking_u` | 3 | 11 | 15 (10 / 4 / 1) | 3 | 3 | 8 |
| `17_course_waitlist` | 5 | 22 | 13 (9 / 3 / 1) | 5 | 3 | 8 |
| `18_order_fulfillment` | 4 | 14 | 12 (8 / 3 / 1) | 5 | 3 | 6 |
| `19_account_security` | 2 | 19 | 12 (7 / 4 / 1) | 4 | 3 | 6 |
| `20_project_ops` | 4 | 16 | 12 (7 / 4 / 1) | 3 | 3 | 6 |
| `22_hospital_xl` | 13 | 35082 | 63 (38 / 21 / 4) | 16 | 6 | 47 |
| `23_job_queue_xl` | 14 | 55793 | 63 (37 / 22 / 4) | 16 | 6 | 50 |
| `24_ecommerce_xl` | 15 | 46155 | 54 (32 / 19 / 3) | 9 | 6 | 38 |
| `25_university_xl` | 14 | 40591 | 70 (42 / 24 / 4) | 15 | 6 | 50 |
| `26_portfolio_xl` | 12 | 55757 | 63 (39 / 20 / 4) | 17 | 6 | 58 |
| `27_distribution_tpcc` | 9 | 112953 | 48 (30 / 15 / 3) | 14 | 6 | 50 |
| `28_campus_wallet_smallbank` | 3 | 150000 | 53 (34 / 16 / 3) | 2 | 6 | 39 |
| `29_windfarm_bird` | 15 | 61727 | 55 (32 / 17 / 6) | 11 | 6 | 49 |
