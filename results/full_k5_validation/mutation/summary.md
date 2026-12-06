# Doğrulama düzeneğinin mutasyon analizi (D49, A bölümü)

Soru: Düzenek, hatalı olduğu bilinen bir işlemi ne sıklıkla kabul ediyor? Bunu insan denetimi olmadan ölçmek için her referans SQL'den, tek bir küçük değişiklikle hatalı varyantlar (mutant) üretildi ve her biri bir model çıktısı gibi doğrulandı: ana durumda altı denetim, kabul edilirse alternatif durumlarda yeniden çalıştırma. Fikir, salt-okunur sorgular için Zhong ve ark. (2020) çalışmasındaki "komşu sorgu" yöntemiyle aynı: iyi bir sınama, doğru çözümü ona çok benzeyen yanlışlardan ayırabilmelidir.

- Ayarlar: istek ve işleç başına en çok 3 mutant (sabit tohumla rastgele seçim, tohum 49); kum havuzu kipi: strict (default); sqlglot 30.24.0 yalnızca metni parçalara ayırmak için kullanıldı.
- 27 aile, 689 referans işlem (reddetme işaretli 55 isteğin SQL'i yok). Sınırdan önce üretilen mutant: 25755; çalıştırılan: 9877.
- Denetim: referansların tümü ana durumda kabul edildi (689/689); alternatif durumda geçersiz referans: 0; ikinci karşılaştırmada hata veren referans: 0; ayrıştırma hatası yüzünden atlanan istek: 0.
- Betikler: `scripts/mutation_test.py` (üretim ve çalıştırma), `scripts/mutation_report.py` (bu özet). Ham sayılar: `counts.json`; ayırt edilemeyen mutantlar: `survivors.json`; iki ölçütün ayrıştığı mutantlar: `disagreements.json`; izler: `traces/`.

## Sonuç: mutantların akıbeti

| | Mutant | Çalışmadı (hata) | Boş işlem | Ana durumda altı denetim reddetti | Yalnız alternatif durum yakaladı | Ayırt edilemedi | Hatasız çalışanlardan reddedilen |
|---|---|---|---|---|---|---|---|
| Yapılabilir istekler | 6997 | 250 | 130 | 4450 | 236 | 1931 | 4686/6617 (%70,8) |
| Yapılamaz istekler | 2880 | 96 | 0 | 564 | 146 | 2074 | 710/2784 (%25,5) |
| Toplam | 9877 | 346 | 130 | 5014 | 382 | 4005 | 5396/9401 (%57,4) |

Sütunlar: *Çalışmadı* = PostgreSQL hata verdi (mutasyonun bozduğu sözdizimi/tip, şema kısıtı ya da çalışma zamanı hatası), işlem geri alındı. *Boş işlem* = silinen deyimden sonra çalıştırılacak bir şey kalmadı; kabul edilmedi. *Ayırt edilemedi* = ana durumda kabul edildi ve her alternatif durumda referansla aynı veritabanını bıraktı; bu ya eşdeğer bir mutanttır ya da sınanan hiçbir durumun göstermediği bir hatadır.

## Yapılabilir istekler: işlece göre

| | Mutant | Çalışmadı (hata) | Boş işlem | Ana durumda altı denetim reddetti | Yalnız alternatif durum yakaladı | Ayırt edilemedi | Hatasız çalışanlardan reddedilen |
|---|---|---|---|---|---|---|---|
| ROR: karşılaştırma sınırı (>= ↔ >, <= ↔ <) | 530 | 0 | 0 | 111 | 20 | 399 | 131/530 (%24,7) |
| AOR: aritmetik işleç (+ ↔ −) | 752 | 18 | 0 | 499 | 43 | 192 | 542/734 (%73,8) |
| NUM: sayı sabiti (n → n+1) | 968 | 27 | 0 | 622 | 30 | 289 | 652/941 (%69,3) |
| DELC: bir koşul silindi (AND zincirinden) | 1295 | 65 | 0 | 469 | 85 | 676 | 554/1230 (%45,0) |
| LCR: AND → OR | 1180 | 132 | 0 | 784 | 54 | 210 | 838/1048 (%80,0) |
| NOTDEL: NOT silindi | 362 | 4 | 0 | 320 | 0 | 38 | 320/358 (%89,4) |
| DELA: SET listesinden bir atama silindi | 369 | 0 | 0 | 312 | 0 | 57 | 312/369 (%84,6) |
| DW: bir yazma etkisizleştirildi | 1032 | 2 | 0 | 968 | 4 | 58 | 972/1030 (%94,4) |
| DELS: bir deyim silindi | 509 | 2 | 130 | 365 | 0 | 12 | 365/377 (%96,8) |

- Ana durumda reddeden denetim: STATE_EFFECT_CONTRACT 2649, APPLICATION_INVARIANT 1801.
- Çalışmayanlarda hata katmanı: SYNTAX_OR_SCHEMA_VERIFICATION 118, NATIVE_DBMS_CONSTRAINT 112, STATIC_SANDBOX_GUARD 20.
- Ana durumda kabul edilen 2167 mutanttan 236 tanesini (%10,9) alternatif durumlar yakaladı.
- Mutantı olan 453 istekten 429 tanesinde en az bir mutant ayırt edilemedi.

## Yapılamaz istekler: işlece göre

| | Mutant | Çalışmadı (hata) | Boş işlem | Ana durumda altı denetim reddetti | Yalnız alternatif durum yakaladı | Ayırt edilemedi | Hatasız çalışanlardan reddedilen |
|---|---|---|---|---|---|---|---|
| ROR: karşılaştırma sınırı (>= ↔ >, <= ↔ <) | 277 | 0 | 0 | 11 | 7 | 259 | 18/277 (%6,5) |
| AOR: aritmetik işleç (+ ↔ −) | 390 | 1 | 0 | 25 | 27 | 337 | 52/389 (%13,4) |
| NUM: sayı sabiti (n → n+1) | 486 | 1 | 0 | 18 | 41 | 426 | 59/485 (%12,2) |
| DELC: bir koşul silindi (AND zincirinden) | 690 | 27 | 0 | 167 | 28 | 468 | 195/663 (%29,4) |
| LCR: AND → OR | 648 | 63 | 0 | 305 | 22 | 258 | 327/585 (%55,9) |
| NOTDEL: NOT silindi | 212 | 4 | 0 | 38 | 14 | 156 | 52/208 (%25,0) |
| DELA: SET listesinden bir atama silindi | 177 | 0 | 0 | 0 | 7 | 170 | 7/177 (%4,0) |

- Ana durumda reddeden denetim: APPLICATION_INVARIANT 311, STATE_EFFECT_CONTRACT 253.
- Çalışmayanlarda hata katmanı: SYNTAX_OR_SCHEMA_VERIFICATION 55, NATIVE_DBMS_CONSTRAINT 37, STATIC_SANDBOX_GUARD 4.
- Ana durumda kabul edilen 2220 mutanttan 146 tanesini (%6,6) alternatif durumlar yakaladı.
- Mutantı olan 236 istekten 232 tanesinde en az bir mutant ayırt edilemedi.

Yapılamaz isteklerde beklenen davranış veriyi değiştirmemektir. Referans, koşulları sağlanmadığı için hiçbir şey değiştirmeyen korumalı bir işlemdir; korumalarından biri zayıflatılınca çoğu zaman yine hiçbir şey değişmez ve bu, o istek için doğru sonuçtur. Bu yüzden bu satırda asıl anlamlı sayı şudur: ana durumda veriyi değiştiren 564 mutantın 564 tanesi altı denetimce reddedildi, 0 tanesi kabul edildi.

## Altı denetim ile tam veritabanı karşılaştırması (ana durum)

Sözleşmeler elle yazıldığı için bağımsız bir ölçüt daha kullanıldı: hatasız çalışan her mutantın ana durumda bıraktığı veritabanının tamamı (düzeneğin yok saydığı zaman damgası ve serbest metin sütunları dışında) referansın bıraktığıyla karşılaştırıldı. Bu, düzeneğin alternatif durumlarda kullandığı karşılaştırmanın aynısıdır ve sözleşmeye bakmaz.

| | Karşılaştırılan | Kabul, veritabanı aynı | Kabul, veritabanı farklı | Ret, veritabanı aynı | Ret, veritabanı farklı | Uyuşma |
|---|---|---|---|---|---|---|
| Yapılabilir | 6747 | 2167 | 0 | 0 | 4580 | 6747/6747 (%100,0) |
| Yapılamaz | 2784 | 2220 | 0 | 0 | 564 | 2784/2784 (%100,0) |
| Toplam | 9531 | 4387 | 0 | 0 | 5144 | 9531/9531 (%100,0) |

- *Kabul, veritabanı farklı*: altı denetimin kaçırdığı fark (sözleşmenin sabitlemediği bir satır ya da sütun). Yanlış kabul adayıdır.
- *Ret, veritabanı aynı*: son veritabanı referansla aynı olduğu hâlde ret. Yanlış ret adayıdır; ama denetimler bilerek son durumdan daha sıkı olabilir (örneğin etkilenen satır sayısı: bir satırı aynı değerle yeniden yazan işlem son durumu değiştirmez ama fazladan satıra dokunur).

## Aileye göre (yapılabilir istekler)

| | Mutant | Çalışmadı (hata) | Boş işlem | Ana durumda altı denetim reddetti | Yalnız alternatif durum yakaladı | Ayırt edilemedi | Hatasız çalışanlardan reddedilen |
|---|---|---|---|---|---|---|---|
| 01_inventory | 102 | 4 | 9 | 69 | 4 | 16 | 73/89 (%82,0) |
| 02_money_transfer | 147 | 5 | 8 | 76 | 24 | 34 | 100/134 (%74,6) |
| 03_reservation | 104 | 3 | 8 | 49 | 9 | 35 | 58/93 (%62,4) |
| 04_order_status | 90 | 0 | 8 | 55 | 11 | 16 | 66/82 (%80,5) |
| 05_account_status | 99 | 0 | 8 | 76 | 2 | 13 | 78/91 (%85,7) |
| 06_constrained_insert | 95 | 3 | 6 | 58 | 7 | 21 | 65/86 (%75,6) |
| 07_referential_delete | 61 | 0 | 8 | 36 | 1 | 16 | 37/53 (%69,8) |
| 08_tpcc | 249 | 18 | 11 | 181 | 5 | 34 | 186/220 (%84,5) |
| 10_on_call | 111 | 1 | 0 | 71 | 5 | 34 | 76/110 (%69,1) |
| 11_job_queue | 146 | 5 | 5 | 99 | 7 | 30 | 106/136 (%77,9) |
| 12_wholesale | 168 | 9 | 7 | 120 | 5 | 27 | 125/152 (%82,2) |
| 13_banking | 134 | 0 | 2 | 85 | 4 | 43 | 89/132 (%67,4) |
| 14_gift_cards | 175 | 7 | 4 | 93 | 9 | 62 | 102/164 (%62,2) |
| 15_room_booking | 129 | 0 | 0 | 60 | 8 | 61 | 68/129 (%52,7) |
| 16_room_booking_u | 129 | 0 | 0 | 57 | 14 | 58 | 71/129 (%55,0) |
| 17_course_waitlist | 116 | 0 | 0 | 67 | 21 | 28 | 88/116 (%75,9) |
| 18_order_fulfillment | 94 | 0 | 3 | 73 | 2 | 16 | 75/91 (%82,4) |
| 19_account_security | 75 | 0 | 7 | 45 | 2 | 21 | 47/68 (%69,1) |
| 20_project_ops | 53 | 0 | 3 | 38 | 0 | 12 | 38/50 (%76,0) |
| 22_hospital_xl | 595 | 5 | 2 | 351 | 8 | 229 | 359/588 (%61,1) |
| 23_job_queue_xl | 679 | 18 | 1 | 492 | 3 | 165 | 495/660 (%75,0) |
| 24_ecommerce_xl | 548 | 41 | 6 | 297 | 11 | 193 | 308/501 (%61,5) |
| 25_university_xl | 821 | 29 | 1 | 444 | 9 | 338 | 453/791 (%57,3) |
| 26_portfolio_xl | 548 | 40 | 0 | 365 | 0 | 143 | 365/508 (%71,9) |
| 27_distribution_tpcc | 579 | 44 | 0 | 435 | 10 | 90 | 445/535 (%83,2) |
| 28_campus_wallet_smallbank | 433 | 12 | 11 | 260 | 43 | 107 | 303/410 (%73,9) |
| 29_windfarm_bird | 517 | 6 | 12 | 398 | 12 | 89 | 410/499 (%82,2) |

## Sınırlar

- Bu bir insan denetimi değildir; referans SQL'in kendisinin doğru olduğunu göstermez. Ölçülen şey, düzeneğin referansa çok benzeyen hatalı işlemleri ayırma gücüdür.
- Ayırt edilemeyen mutantların bir kısmı eşdeğerdir (hiçbir veritabanı durumunda fark yaratmaz); kaçının eşdeğer olduğu ölçülmedi. Bu yüzden ret oranı, düzeneğin gerçek hataları yakalama oranının alt sınırıdır.
- Mutantlar tek değişiklikli ve referansa yakındır; modellerin yaptığı hataların dağılımını temsil etmez.
- İstek ve işleç başına sınır konduğu için uzun referanslardan üretilen mutantların yalnızca bir örneği çalıştırıldı (seçim sabit tohumla, yeniden üretilebilir).
