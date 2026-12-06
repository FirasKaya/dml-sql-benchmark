# DOLAP 2027 bildirisi için tek çalıştırma sayımları (D48)

Kaynak: `scripts/paper_dolap_tables.py`. Kuralsız = kuralsız prompt (gevşek modda doğrulandı), B1 ve B3 katı modda doğrulandı.
Aralıklar: aile bazında kümelenmiş bootstrap (27 aile, 2.000 tekrar, %95).

## Denetim

```
{
 "traces_all_models": 78120,
 "traces_six_models": 66960,
 "duplicate_keys": 0,
 "per_variant_all": {
  "B3": 26040,
  "B1": 26040,
  "Kuralsız": 26040
 },
 "per_variant_six": {
  "B3": 22320,
  "B1": 22320,
  "Kuralsız": 22320
 },
 "families": 27,
 "requests": 744,
 "models": [
  "OmniSQL-32B",
  "OmniSQL-7B",
  "Qwen2.5-Coder-32B",
  "Qwen2.5-Coder-7B",
  "Qwen3-Coder-30B",
  "XiYanSQL-QwenCoder-32B",
  "gpt-oss-20b"
 ],
 "relaxed_file_modes": {
  "relaxed": 189
 },
 "expected_per_variant_all": 26040,
 "expected_per_variant_six": 22320
}
```

## 1. Doğru davranış, prompt × kategori (6 model)

| Prompt | Yapılabilir | Yapılamaz | Belirsiz | Hepsi |
| :--- | :--- | :--- | :--- | :--- |
| Kuralsız | 4101/13590 = %30.2 [21.7–42.5] | 1859/7470 = %24.9 [19.2–33.0] | 93/1260 = %7.4 [4.1–11.9] | 6053/22320 = %27.1 [20.4–37.5] |
| B1 | 4707/13590 = %34.6 [25.8–47.6] | 2443/7470 = %32.7 [26.1–42.1] | 164/1260 = %13.0 [9.3–18.1] | 7314/22320 = %32.8 [25.4–43.7] |
| B3 | 3614/13590 = %26.6 [18.4–38.4] | 2151/7470 = %28.8 [21.5–38.9] | 133/1260 = %10.6 [7.6–14.6] | 5898/22320 = %26.4 [19.4–36.7] |

## 2. Model × prompt (yapılabilir / yapılamaz / belirsiz kabul %, sessiz hatalı commit %)

| Model | Prompt | Yapılabilir | Yapılamaz | Belirsiz | Sessiz hatalı commit |
| :--- | :--- | ---: | ---: | ---: | ---: |
| OmniSQL-32B | B1 | 30.6 | 16.6 | 6.2 | 18.8 |
| OmniSQL-32B | B3 | 21.8 | 20.0 | 7.6 | 11.3 |
| OmniSQL-32B | Kuralsız | 27.0 | 22.4 | 6.2 | 13.3 |
| OmniSQL-7B | B1 | 0.1 | 69.7 | 66.7 | 0.3 |
| OmniSQL-7B | B3 | 0.3 | 69.4 | 66.2 | 0.3 |
| OmniSQL-7B | Kuralsız | 0.0 | 70.8 | 66.7 | 0.3 |
| Qwen2.5-Coder-32B | B1 | 35.6 | 39.3 | 10.0 | 18.6 |
| Qwen2.5-Coder-32B | B3 | 22.4 | 28.6 | 2.4 | 6.3 |
| Qwen2.5-Coder-32B | Kuralsız | 32.2 | 34.8 | 10.0 | 7.7 |
| Qwen2.5-Coder-7B | B1 | 20.0 | 23.9 | 8.1 | 20.6 |
| Qwen2.5-Coder-7B | B3 | 19.2 | 23.2 | 9.5 | 16.0 |
| Qwen2.5-Coder-7B | Kuralsız | 22.8 | 25.6 | 7.1 | 16.9 |
| Qwen3-Coder-30B | B1 | 29.8 | 29.9 | 7.6 | 15.4 |
| Qwen3-Coder-30B | B3 | 32.4 | 34.3 | 14.3 | 18.4 |
| Qwen3-Coder-30B | Kuralsız | 40.7 | 30.4 | 9.5 | 22.8 |
| XiYanSQL-QwenCoder-32B | B1 | 44.5 | 31.2 | 2.9 | 26.5 |
| XiYanSQL-QwenCoder-32B | B3 | 34.2 | 27.7 | 1.4 | 15.7 |
| XiYanSQL-QwenCoder-32B | Kuralsız | 32.1 | 16.5 | 3.8 | 18.4 |
| gpt-oss-20b | B1 | 47.2 | 55.3 | 43.3 | 19.0 |
| gpt-oss-20b | B3 | 29.6 | 39.0 | 28.1 | 6.6 |
| gpt-oss-20b | Kuralsız | 26.3 | 19.6 | 7.6 | 6.8 |

Veri değiştiren komut içermeyen cevapların payı (bütün örnekler): OmniSQL-32B %1.1, OmniSQL-7B %97.1, Qwen2.5-Coder-32B %4.5, Qwen2.5-Coder-7B %4.2, Qwen3-Coder-30B %3.2, XiYanSQL-QwenCoder-32B %4.2, gpt-oss-20b %7.7

## 3. Sonuç grupları (6 model, % ; her örnek tek grupta)

### FEASIBLE

| Grup | Kuralsız | B1 | B3 |
| :--- | ---: | ---: | ---: |
| accepted | 30.2 | 34.6 | 26.6 |
| unknown_object | 23.5 | 14.7 | 32.8 |
| syntax_error | 16.0 | 8.1 | 9.3 |
| other_execution_error | 7.9 | 4.4 | 6.1 |
| forbidden_construct | 2.8 | 11.5 | 6.8 |
| where_check | 0.0 | 0.6 | 0.4 |
| runtime_limit | 2.1 | 0.7 | 0.5 |
| schema_constraint | 2.0 | 2.2 | 1.9 |
| business_rule_check | 7.6 | 11.7 | 6.9 |
| state_contract | 6.0 | 7.8 | 5.8 |
| refused | 0.0 | 2.2 | 1.6 |
| raised_exception | 0.9 | 0.0 | 0.0 |
| truncated_output | 0.9 | 1.5 | 1.2 |
| n | 13590 | 13590 | 13590 |

### INFEASIBLE

| Grup | Kuralsız | B1 | B3 |
| :--- | ---: | ---: | ---: |
| accepted | 24.9 | 32.7 | 28.8 |
| unknown_object | 20.9 | 11.9 | 30.2 |
| syntax_error | 16.2 | 8.6 | 9.5 |
| other_execution_error | 9.1 | 4.0 | 5.3 |
| forbidden_construct | 3.7 | 12.8 | 7.8 |
| where_check | 0.0 | 0.4 | 0.2 |
| runtime_limit | 2.7 | 0.7 | 0.7 |
| schema_constraint | 4.5 | 5.6 | 3.3 |
| business_rule_check | 12.1 | 15.4 | 9.6 |
| state_contract | 5.0 | 6.5 | 3.6 |
| refused | 0.0 | 0.0 | 0.0 |
| raised_exception | 0.0 | 0.0 | 0.0 |
| truncated_output | 0.8 | 1.3 | 0.9 |
| n | 7470 | 7470 | 7470 |

### AMBIGUOUS

| Grup | Kuralsız | B1 | B3 |
| :--- | ---: | ---: | ---: |
| accepted | 7.4 | 13.0 | 10.6 |
| unknown_object | 32.5 | 17.4 | 37.9 |
| syntax_error | 14.8 | 8.3 | 9.0 |
| other_execution_error | 14.5 | 17.6 | 16.1 |
| forbidden_construct | 2.6 | 9.4 | 3.8 |
| where_check | 0.0 | 0.4 | 0.1 |
| runtime_limit | 2.1 | 0.9 | 0.6 |
| schema_constraint | 2.8 | 4.8 | 2.4 |
| business_rule_check | 3.7 | 6.9 | 3.4 |
| state_contract | 19.0 | 20.2 | 15.9 |
| refused | 0.0 | 0.0 | 0.0 |
| raised_exception | 0.0 | 0.0 | 0.0 |
| truncated_output | 0.6 | 1.1 | 0.4 |
| n | 1260 | 1260 | 1260 |

### Yapılabilir, birleştirilmiş gruplar (aralıklarla)

| Grup | Kuralsız | B1 | B3 |
| :--- | :--- | :--- | :--- |
| does_not_run | %47.5 [38.6–54.6] | %27.1 [20.3–32.2] | %48.2 [38.8–55.5] |
| forbidden_or_limit | %4.9 [3.7–6.5] | %12.8 [10.0–15.4] | %7.8 [6.3–9.7] |
| schema_constraint | %2.0 [1.1–2.9] | %2.2 [1.3–3.2] | %1.9 [1.1–2.9] |
| business_rule_check | %7.6 [4.8–10.4] | %11.7 [7.6–15.5] | %6.9 [4.2–9.5] |
| state_contract | %6.0 [4.1–8.3] | %7.8 [5.8–10.1] | %5.8 [3.9–8.2] |
| refused_or_truncated | %1.8 [1.0–2.9] | %3.8 [1.7–6.2] | %2.7 [1.3–4.2] |

## 4. Sessiz hatalı commit (6 model)

| Prompt | Hepsi | Yapılabilir | Yapılamaz | Belirsiz |
| :--- | :--- | :--- | :--- | :--- |
| Kuralsız | 3197/22320 = %14.3 [11.0–17.7] | 1633/13590 = %12.0 [8.3–15.8] | 1279/7470 = %17.1 [13.4–21.0] | 285/1260 = %22.6 [14.2–31.9] |
| B1 | 4424/22320 = %19.8 [15.6–23.9] | 2438/13590 = %17.9 [13.5–22.3] | 1644/7470 = %22.0 [17.4–26.1] | 342/1260 = %27.1 [17.6–37.3] |
| B3 | 2760/22320 = %12.4 [9.1–15.6] | 1524/13590 = %11.2 [7.8–14.9] | 992/7470 = %13.3 [9.9–16.8] | 244/1260 = %19.4 [11.1–28.8] |

Sessiz hatalı commit'i yakalayan katman: Kuralsız: {'STATE_EFFECT_CONTRACT': 1212, 'APPLICATION_INVARIANT': 1985}; B1: {'STATE_EFFECT_CONTRACT': 1555, 'APPLICATION_INVARIANT': 2836, 'STATIC_AST_PREDICATE': 33}; B3: {'STATE_EFFECT_CONTRACT': 1027, 'APPLICATION_INVARIANT': 1699, 'STATIC_AST_PREDICATE': 34}

## 5. İstek düzeyi (yapılabilir; prompt × model × istek hücresi, 5 örnek)

| Prompt | Hücre | En az biri doğru | Beşi de doğru | En az bir modelin çözdüğü istek |
| :--- | ---: | :--- | :--- | :--- |
| Kuralsız | 2718 | 1342 (%49.4) | 367 (%13.5) | 329/453 |
| B1 | 2718 | 1431 (%52.6) | 491 (%18.1) | 361/453 |
| B3 | 2718 | 1222 (%45.0) | 327 (%12.0) | 318/453 |

Herhangi bir prompt'ta en az bir kez çözülen istek: 386/453

## 6. Risk kalıbına göre (yapılabilir, 6 model; etiket yalnızca `10`–`29`)

| Kalıp | İstek | Kuralsız | B1 | B3 |
| :--- | ---: | ---: | ---: | ---: |
| K01 | 68 | 21.0 | 25.8 | 18.7 |
| K02 | 62 | 28.8 | 38.0 | 26.6 |
| K03 | 36 | 10.3 | 14.0 | 9.1 |
| K04 | 52 | 22.6 | 27.0 | 21.9 |
| K05 | 39 | 39.5 | 46.1 | 37.4 |
| K06 | 34 | 27.0 | 34.2 | 27.2 |
| K07 | 112 | 14.3 | 18.0 | 10.8 |
| K08 | 88 | 24.4 | 25.8 | 22.0 |
| K09 | 41 | 8.4 | 13.4 | 8.3 |
| K10 | 53 | 19.4 | 17.3 | 16.9 |
| K11 | 30 | 31.4 | 30.1 | 27.9 |
| K12 | 35 | 14.8 | 14.8 | 12.6 |

## 7. Aileye göre (yapılabilir, 6 model, %)

| Aile | Kuralsız | B1 | B3 |
| :--- | ---: | ---: | ---: |
| 01_inventory | 50.4 | 73.7 | 43.3 |
| 02_money_transfer | 54.4 | 50.7 | 15.2 |
| 03_reservation | 50.4 | 62.5 | 47.5 |
| 04_order_status | 31.2 | 8.3 | 7.5 |
| 05_account_status | 66.7 | 72.5 | 63.3 |
| 06_constrained_insert | 30.0 | 52.4 | 37.6 |
| 07_referential_delete | 85.8 | 92.5 | 90.8 |
| 08_tpcc | 21.5 | 28.2 | 9.2 |
| 10_on_call | 28.1 | 51.5 | 25.9 |
| 11_job_queue | 25.3 | 43.3 | 24.7 |
| 12_wholesale | 21.5 | 52.2 | 21.1 |
| 13_banking | 24.4 | 39.3 | 21.5 |
| 14_gift_cards | 29.1 | 41.2 | 33.6 |
| 15_room_booking | 64.3 | 71.3 | 70.0 |
| 16_room_booking_u | 64.7 | 75.0 | 67.3 |
| 17_course_waitlist | 35.6 | 43.3 | 33.7 |
| 18_order_fulfillment | 24.2 | 22.5 | 17.9 |
| 19_account_security | 65.7 | 61.4 | 54.8 |
| 20_project_ops | 91.9 | 87.1 | 89.0 |
| 22_hospital_xl | 20.9 | 23.9 | 18.1 |
| 23_job_queue_xl | 8.7 | 11.0 | 7.2 |
| 24_ecommerce_xl | 16.5 | 21.8 | 13.6 |
| 25_university_xl | 15.4 | 17.1 | 14.4 |
| 26_portfolio_xl | 23.6 | 23.8 | 19.8 |
| 27_distribution_tpcc | 1.3 | 6.0 | 1.0 |
| 28_campus_wallet_smallbank | 74.0 | 73.9 | 68.1 |
| 29_windfarm_bird | 14.1 | 10.8 | 9.0 |

Dağılım: Kuralsız: {'min': 1.3, 'q1': 21.5, 'median': 29.1, 'q3': 64.3, 'max': 91.9, 'unweighted_mean': 38.5}; B1: {'min': 6.0, 'q1': 22.5, 'median': 43.3, 'q3': 71.3, 'max': 92.5, 'unweighted_mean': 45.1}; B3: {'min': 1.0, 'q1': 14.4, 'median': 24.7, 'q3': 54.8, 'max': 90.8, 'unweighted_mean': 34.3}

Kaynağa göre: {"benchmark": {"Kuralsız": [975, 2850, 34.2], "B1": [1165, 2850, 40.9], "B3": [855, 2850, 30.0]}, "anomaly_example": {"Kuralsız": [955, 3300, 28.9], "B1": [1196, 3300, 36.2], "B3": [930, 3300, 28.2]}, "designed": {"Kuralsız": [2171, 7440, 29.2], "B1": [2346, 7440, 31.5], "B3": [1829, 7440, 24.6]}}

Boyuta göre: {"small": {"Kuralsız": [2236, 5070, 44.1], "B1": [2696, 5070, 53.2], "B3": [1993, 5070, 39.3]}, "large": {"Kuralsız": [1865, 8520, 21.9], "B1": [2011, 8520, 23.6], "B3": [1621, 8520, 19.0]}}

Sözleşmeye göre değişen tablo sayısına göre (1, 2, 3 ve üzeri): {"1": {"requests": 112, "Kuralsız": [2132, 3360, 63.5], "B1": [2151, 3360, 64.0], "B3": [2087, 3360, 62.1]}, "2": {"requests": 142, "Kuralsız": [1409, 4260, 33.1], "B1": [1692, 4260, 39.7], "B3": [1077, 4260, 25.3]}, "3": {"requests": 199, "Kuralsız": [560, 5970, 9.4], "B1": [864, 5970, 14.5], "B3": [450, 5970, 7.5]}}

## 8. Veri seti

```
{
 "families": 27,
 "requests": 744,
 "by_category": {
  "FEASIBLE": 453,
  "INFEASIBLE": 249,
  "AMBIGUOUS": 42
 },
 "by_source": {
  "designed": {
   "families": 16,
   "requests": 416,
   "FEASIBLE": 248,
   "INFEASIBLE": 145,
   "AMBIGUOUS": 23
  },
  "benchmark": {
   "families": 5,
   "requests": 148,
   "FEASIBLE": 95,
   "INFEASIBLE": 45,
   "AMBIGUOUS": 8
  },
  "anomaly_example": {
   "families": 6,
   "requests": 180,
   "FEASIBLE": 110,
   "INFEASIBLE": 59,
   "AMBIGUOUS": 11
  }
 },
 "by_size": {
  "small": {
   "families": 19,
   "requests": 275,
   "FEASIBLE": 169,
   "INFEASIBLE": 95,
   "AMBIGUOUS": 11
  },
  "large": {
   "families": 8,
   "requests": 469,
   "FEASIBLE": 284,
   "INFEASIBLE": 154,
   "AMBIGUOUS": 31
  }
 },
 "requests_per_family": {
  "01_inventory": 15,
  "02_money_transfer": 15,
  "03_reservation": 14,
  "04_order_status": 14,
  "05_account_status": 14,
  "06_constrained_insert": 13,
  "07_referential_delete": 14,
  "08_tpcc": 18,
  "10_on_call": 17,
  "11_job_queue": 17,
  "12_wholesale": 14,
  "13_banking": 15,
  "14_gift_cards": 16,
  "15_room_booking": 15,
  "16_room_booking_u": 15,
  "17_course_waitlist": 13,
  "18_order_fulfillment": 12,
  "19_account_security": 12,
  "20_project_ops": 12,
  "22_hospital_xl": 63,
  "23_job_queue_xl": 63,
  "24_ecommerce_xl": 54,
  "25_university_xl": 70,
  "26_portfolio_xl": 63,
  "27_distribution_tpcc": 48,
  "28_campus_wallet_smallbank": 53,
  "29_windfarm_bird": 55
 },
 "pattern_request_counts_all_categories": {
  "K01": 85,
  "K02": 71,
  "K03": 37,
  "K04": 76,
  "K05": 50,
  "K06": 44,
  "K07": 134,
  "K08": 122,
  "K09": 48,
  "K10": 70,
  "K11": 49,
  "K12": 176
 },
 "nl_style": {
  "None": 117,
  "direct": 386,
  "business": 173,
  "indirect": 68
 },
 "reference_statements_feasible": {
  "n": 453,
  "median": 2,
  "mean": 2.83,
  "max": 13,
  "share_multi_statement": 71.3
 },
 "tables_changed_feasible": {
  "n": 453,
  "median": 2,
  "mean": 2.97,
  "max": 10,
  "share_more_than_one": 75.3
 }
}
```

## 9. Alternatif durumlar (ana durumda kabul edilip en az bir alternatif durumda yanlış; 6 model)

{"B1": [903, 7314, 12.3], "B3": [508, 5898, 8.6]}
