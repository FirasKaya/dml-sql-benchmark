# İkinci DeepReview turu için yeniden sayımlar (D54, 5 Aralık 2026)

Yeni SQL üretimi ve veritabanı koşusu yok; kayıtlı izler yeniden sayıldı. Altı model, ana veri seti (27 aile, 744 istek).

## 1. Alternatif durumlarda başarısız olan adaylar, istek türüne göre

Payda: ana durumda doğru davranan adaylar. Pay: en az bir alternatif durumda yanlış olanlar.

| Prompt | Hepsi | Yapılabilir | Yapılamaz | Belirsiz | Ret işaretli adaylar (başarısız / hepsi) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Free | 555/6053 = %9.2 | 493/4101 = %12.0 | 61/1859 = %3.3 | 1/93 = %1.1 | 0/0 |
| Strict | 903/7314 = %12.3 | 819/4707 = %17.4 | 81/2443 = %3.3 | 3/164 = %1.8 | 23/934 |
| Cte | 508/5898 = %8.6 | 449/3614 = %12.4 | 58/2151 = %2.7 | 1/133 = %0.8 | 19/854 |

Başarısız koşuların türü (aday × durum): Free: yapılabilir ERROR 6, yapılabilir SILENT_WRONG 597, yapılamaz ERROR 20, yapılamaz SILENT_WRONG 43, belirsiz SILENT_WRONG 1; Strict: yapılabilir ERROR 3, yapılabilir SILENT_WRONG 1033, yapılamaz ERROR 6, yapılamaz SILENT_WRONG 63, yapılamaz WRONG_REFUSAL 23, belirsiz SILENT_WRONG 3; Cte: yapılabilir ERROR 3, yapılabilir SILENT_WRONG 550, yapılamaz ERROR 3, yapılamaz SILENT_WRONG 37, yapılamaz WRONG_REFUSAL 19, belirsiz SILENT_WRONG 1.

## 2. OmniSQL-7B ne döndürüyor

11160 adayın türleri: select_query 10679, contains_a_data_modifying_keyword 327, other_text 144, only_comments_or_refusal_marker 10. Yalnızca SELECT sorgusu: bütün adayların %95.7'i, veri değiştiren anahtar sözcük içermeyenlerin %98.6'i.

## 3. WITH kullanan adaylar

| Prompt | WITH kullanan | Kabul edilen yapılabilir adaylar içinde WITH kullanan |
| :--- | ---: | ---: |
| Strict | 3401/22320 = %15.2 | 161/4707 = %3.4 |
| Cte | 14143/22320 = %63.4 | 1314/3614 = %36.4 |

Strict promptu WITH'i yasaklıyor; düzenek bu kuralı denetlemiyor (kısıtlayıcı modda da WITH serbest).

## 4. Bilinmeyen nesne hataları ve sonraki deyimde kullanılan WITH adı (yapılabilir istekler)

| Prompt | Bilinmeyen nesne | Tanımsız tablo (42P01) içinde: WITH adı sonraki deyimde | Bilinmeyen nesne hataları içindeki pay | Bütün adaylar içindeki pay |
| :--- | ---: | ---: | ---: | ---: |
| Strict | 1993/13590 = %14.7 | 609/867 = %70.2 | %30.6 | %4.5 |
| Cte | 4462/13590 = %32.8 | 2723/2946 = %92.4 | %61.0 | %20.0 |

Ölçüt statik: aday bir WITH adını, o adı tanımlamayan sonraki bir deyimde FROM, JOIN, UPDATE, INTO ya da USING'den sonra kullanıyor ve PostgreSQL tanımsız tablo hatası veriyor. Hata iletisi izlerde tutulmadığı için eksik tablonun adı doğrudan okunmadı.
