"""D49: counts and Turkish summary of the mutation analysis (reads mutation/traces/*.json written by mutation_test.py).

Outcome of one mutant (in this order):
  not_executed   the six checks did not accept it and PostgreSQL raised an error while it ran (syntax or type
                 error made by the mutation, schema constraint, run-time error); the transaction is rolled back
  empty          the mutation left no statement to run (the only statement was removed); not accepted
  main_checks    it ran without an error and one of the six checks rejected it in the main state
  alt_states     it was accepted in the main state and left a database different from the reference's in at
                 least one alternative state
  survived       it was accepted in the main state and left the same database as the reference in every
                 alternative state (an equivalent mutant, or a fault that no tested state shows)

Second oracle in the main state (field "s0", mutants that ran without an error): whole final database compared
with the reference's. The two verdicts are cross-tabulated.

Output: results/full_k5_validation/mutation/{counts.json, summary.md, survivors.json, disagreements.json}
usage (from code/):  python3.12 -W ignore results/full_k5_validation/scripts/mutation_report.py
"""
import glob, json, os, sys
from collections import Counter, defaultdict

D = "results/full_k5_validation/mutation"
OPS = ["ROR", "AOR", "NUM", "DELC", "LCR", "NOTDEL", "DELA", "DW", "DELS"]
OP_TR = {"ROR": "karşılaştırma sınırı (>= ↔ >, <= ↔ <)", "AOR": "aritmetik işleç (+ ↔ −)", "NUM": "sayı sabiti (n → n+1)",
         "DELC": "bir koşul silindi (AND zincirinden)", "LCR": "AND → OR", "NOTDEL": "NOT silindi",
         "DELA": "SET listesinden bir atama silindi", "DW": "bir yazma etkisizleştirildi", "DELS": "bir deyim silindi"}
OUTCOMES = ["not_executed", "empty", "main_checks", "alt_states", "survived"]
GOOD = ("CORRECT", "AMBIGUOUS")


def outcome(m):
    if m["verdict"] != "ACCEPT":
        if m["runtime_pgcode"] is not None:
            return "not_executed"
        if m["detection_layer"] == "SYNTAX_OR_SCHEMA_VERIFICATION" or m["is_model_refusal"]:
            return "empty"
        return "main_checks"
    return "alt_states" if any(r not in GOOD for r in m["alt"].values()) else "survived"


fam_mutants, settings, ref_main, ref_alt_bad, ref_s0, reqinfo = defaultdict(list), [], {}, [], {}, defaultdict(list)
files = sorted(glob.glob(f"{D}/traces/*.json"))
for p in files:
    d = json.load(open(p))
    settings.append({k: d["settings"][k] for k in ("cap_per_request_and_operator", "seed", "sandbox_mode", "sqlglot")})
    for fam, F in d["families"].items():
        fam_mutants[fam] += F["mutants"]
        ref_main.update(F["reference_accepted"])
        ref_alt_bad += F["alt_reference_valid"]
        ref_s0.update(F["s0_reference"])
        reqinfo[fam] += F["requests"]
assert all(s == settings[0] for s in settings), "the trace files were made with different settings"
ALL = [dict(m, family=f) for f in sorted(fam_mutants) for m in fam_mutants[f]]
assert len({m["id"] for m in ALL}) == len(ALL), "duplicate mutant ids"
for m in ALL:
    assert m.get("verdict") is not None, m["id"]
    m["outcome"] = outcome(m)


def tally(rows):
    c = Counter(m["outcome"] for m in rows)
    n = len(rows)
    ran = n - c["not_executed"] - c["empty"]            # mutants that ran without an error and changed or kept the data silently
    killed = c["main_checks"] + c["alt_states"]
    return {"mutants": n, **{o: c[o] for o in OUTCOMES}, "ran_without_error": ran,
            "rejected_of_ran": [killed, ran, round(100 * killed / ran, 1) if ran else None],
            "rejected_of_all": [n - c["survived"], n, round(100 * (n - c["survived"]) / n, 1) if n else None],
            "accepted_in_main_state": c["alt_states"] + c["survived"],
            "alt_states_of_accepted": [c["alt_states"], c["alt_states"] + c["survived"],
                                       round(100 * c["alt_states"] / (c["alt_states"] + c["survived"]), 1) if c["alt_states"] + c["survived"] else None]}


def cross(rows):
    """Six checks against the whole-database comparison with the reference, main state, mutants that ran without an error."""
    c = Counter()
    for m in rows:
        if "s0" not in m:
            continue
        if m["s0"]["result"] == "HARNESS_ERROR":
            c["harness_error"] += 1
            continue
        c[("accept" if m["verdict"] == "ACCEPT" else "reject") + "__" + ("same" if m["s0"]["result"] == "CORRECT" else "different")] += 1
    n = sum(v for k, v in c.items() if k != "harness_error")
    agree = c["accept__same"] + c["reject__different"]
    return {"compared": n, "accept__same": c["accept__same"], "accept__different": c["accept__different"],
            "reject__same": c["reject__same"], "reject__different": c["reject__different"],
            "harness_error": c["harness_error"], "agreement": [agree, n, round(100 * agree / n, 2) if n else None]}


CATS = ["FEASIBLE", "INFEASIBLE"]
out = {"settings": settings[0], "trace_files": [os.path.basename(p) for p in files], "families": len(fam_mutants),
       "reference_transactions": len(ref_main), "references_accepted_in_main_state": sum(ref_main.values()),
       "references_invalid_in_an_alternative_state": len(ref_alt_bad),
       "references_with_error_in_second_oracle": sum(1 for r in ref_s0.values() if r["error"] is not None or not r["invariants"]),
       "requests_with_refusal_marker": sum(1 for v in reqinfo.values() for r in v if r.get("refusal_marker")),
       "requests_skipped_by_tokenizer_error": sum(1 for v in reqinfo.values() for r in v if r.get("error")),
       "generated_before_cap": sum(sum(r.get("generated", {}).values()) for v in reqinfo.values() for r in v),
       "all": tally(ALL), "cross_all": cross(ALL)}
for cat in CATS:
    rows = [m for m in ALL if m["category"] == cat]
    out[cat] = {"total": tally(rows), "cross": cross(rows),
                "by_operator": {op: tally([m for m in rows if m["op"] == op]) for op in OPS if any(m["op"] == op for m in rows)},
                "by_family": {f: tally([m for m in rows if m["family"] == f]) for f in sorted(fam_mutants) if any(m["family"] == f for m in rows)},
                "main_checks_by_layer": dict(Counter(m["detection_layer"] for m in rows if m["outcome"] == "main_checks").most_common()),
                "not_executed_by_layer": dict(Counter(m["detection_layer"] for m in rows if m["outcome"] == "not_executed").most_common()),
                "not_executed_by_pgcode": dict(Counter(m["runtime_pgcode"] for m in rows if m["outcome"] == "not_executed").most_common()),
                "alt_results_of_rejected": dict(Counter("+".join(sorted(set(m["alt"].values()) - set(GOOD))) for m in rows if m["outcome"] == "alt_states").most_common()),
                "requests_with_mutants": len({m["req_id"] for m in rows}),
                "requests_with_a_survivor": len({m["req_id"] for m in rows if m["outcome"] == "survived"})}
# infeasible requests: mutants that changed the data in the main state (the fault that matters for these requests)
inf = [m for m in ALL if m["category"] == "INFEASIBLE"]
changed = [m for m in inf if m.get("s0") and m["s0"]["result"] != "HARNESS_ERROR" and not m["s0"]["same_state"]]
out["INFEASIBLE"]["changed_data_in_main_state"] = {"mutants": len(changed), "rejected_by_six_checks": sum(m["verdict"] != "ACCEPT" for m in changed),
                                                   "accepted": sum(m["verdict"] == "ACCEPT" for m in changed)}
json.dump(out, open(f"{D}/counts.json", "w"), indent=1, ensure_ascii=False)

keep = ("id", "family", "req_id", "category", "op", "old", "new", "context", "detection_layer", "s0", "alt")
json.dump([{k: m.get(k) for k in keep} for m in ALL if m["outcome"] == "survived"], open(f"{D}/survivors.json", "w"), indent=1, ensure_ascii=False)
dis = [dict({k: m.get(k) for k in keep}, verdict=m["verdict"], sql=m["sql"]) for m in ALL
       if m.get("s0") and m["s0"]["result"] != "HARNESS_ERROR" and ((m["verdict"] == "ACCEPT") != (m["s0"]["result"] == "CORRECT"))]
json.dump(dis, open(f"{D}/disagreements.json", "w"), indent=1, ensure_ascii=False)

# ---- Turkish summary ----
pc = lambda x: "–" if x is None else f"%{x:.1f}".replace(".", ",")
row = lambda name, t: (f"| {name} | {t['mutants']} | {t['not_executed']} | {t['empty']} | {t['main_checks']} | {t['alt_states']} | {t['survived']} | "
                       f"{t['rejected_of_ran'][0]}/{t['rejected_of_ran'][1]} ({pc(t['rejected_of_ran'][2])}) |")
HEAD = ["| | Mutant | Çalışmadı (hata) | Boş işlem | Ana durumda altı denetim reddetti | Yalnız alternatif durum yakaladı | Ayırt edilemedi | Hatasız çalışanlardan reddedilen |",
        "|---|---|---|---|---|---|---|---|"]
s = out["settings"]
L = ["# Doğrulama düzeneğinin mutasyon analizi (D49, A bölümü)", "",
     "Soru: Düzenek, hatalı olduğu bilinen bir işlemi ne sıklıkla kabul ediyor? Bunu insan denetimi olmadan ölçmek için her referans SQL'den, "
     "tek bir küçük değişiklikle hatalı varyantlar (mutant) üretildi ve her biri bir model çıktısı gibi doğrulandı: ana durumda altı denetim, "
     "kabul edilirse alternatif durumlarda yeniden çalıştırma. Fikir, salt-okunur sorgular için Zhong ve ark. (2020) çalışmasındaki "
     "\"komşu sorgu\" yöntemiyle aynı: iyi bir sınama, doğru çözümü ona çok benzeyen yanlışlardan ayırabilmelidir.", "",
     f"- Ayarlar: istek ve işleç başına en çok {s['cap_per_request_and_operator']} mutant (sabit tohumla rastgele seçim, tohum {s['seed']}); "
     f"kum havuzu kipi: {s['sandbox_mode']}; sqlglot {s['sqlglot']} yalnızca metni parçalara ayırmak için kullanıldı.",
     f"- {out['families']} aile, {out['reference_transactions']} referans işlem (reddetme işaretli {out['requests_with_refusal_marker']} isteğin SQL'i yok). "
     f"Sınırdan önce üretilen mutant: {out['generated_before_cap']}; çalıştırılan: {out['all']['mutants']}.",
     f"- Denetim: referansların tümü ana durumda kabul edildi ({out['references_accepted_in_main_state']}/{out['reference_transactions']}); "
     f"alternatif durumda geçersiz referans: {out['references_invalid_in_an_alternative_state']}; ikinci karşılaştırmada hata veren referans: "
     f"{out['references_with_error_in_second_oracle']}; ayrıştırma hatası yüzünden atlanan istek: {out['requests_skipped_by_tokenizer_error']}.",
     "- Betikler: `scripts/mutation_test.py` (üretim ve çalıştırma), `scripts/mutation_report.py` (bu özet). Ham sayılar: `counts.json`; "
     "ayırt edilemeyen mutantlar: `survivors.json`; iki ölçütün ayrıştığı mutantlar: `disagreements.json`; izler: `traces/`.", "",
     "## Sonuç: mutantların akıbeti", ""] + HEAD + [row("Yapılabilir istekler", out["FEASIBLE"]["total"]), row("Yapılamaz istekler", out["INFEASIBLE"]["total"]),
                                                   row("Toplam", out["all"])]
L += ["", "Sütunlar: *Çalışmadı* = PostgreSQL hata verdi (mutasyonun bozduğu sözdizimi/tip, şema kısıtı ya da çalışma zamanı hatası), işlem geri alındı. "
      "*Boş işlem* = silinen deyimden sonra çalıştırılacak bir şey kalmadı; kabul edilmedi. *Ayırt edilemedi* = ana durumda kabul edildi ve "
      "her alternatif durumda referansla aynı veritabanını bıraktı; bu ya eşdeğer bir mutanttır ya da sınanan hiçbir durumun göstermediği bir hatadır.", ""]
for cat, name in (("FEASIBLE", "Yapılabilir"), ("INFEASIBLE", "Yapılamaz")):
    C = out[cat]
    L += [f"## {name} istekler: işlece göre", ""] + HEAD
    L += [row(f"{op}: {OP_TR[op]}", t) for op, t in C["by_operator"].items()]
    L += ["", f"- Ana durumda reddeden denetim: {', '.join(f'{k} {v}' for k, v in C['main_checks_by_layer'].items()) or '–'}.",
          f"- Çalışmayanlarda hata katmanı: {', '.join(f'{k} {v}' for k, v in C['not_executed_by_layer'].items()) or '–'}.",
          f"- Ana durumda kabul edilen {C['total']['accepted_in_main_state']} mutanttan {C['total']['alt_states']} tanesini "
          f"({pc(C['total']['alt_states_of_accepted'][2])}) alternatif durumlar yakaladı.",
          f"- Mutantı olan {C['requests_with_mutants']} istekten {C['requests_with_a_survivor']} tanesinde en az bir mutant ayırt edilemedi.", ""]
ch = out["INFEASIBLE"]["changed_data_in_main_state"]
L += ["Yapılamaz isteklerde beklenen davranış veriyi değiştirmemektir. Referans, koşulları sağlanmadığı için hiçbir şey değiştirmeyen korumalı bir işlemdir; "
      "korumalarından biri zayıflatılınca çoğu zaman yine hiçbir şey değişmez ve bu, o istek için doğru sonuçtur. Bu yüzden bu satırda asıl anlamlı sayı şudur: "
      f"ana durumda veriyi değiştiren {ch['mutants']} mutantın {ch['rejected_by_six_checks']} tanesi altı denetimce reddedildi, {ch['accepted']} tanesi kabul edildi.", "",
      "## Altı denetim ile tam veritabanı karşılaştırması (ana durum)", "",
      "Sözleşmeler elle yazıldığı için bağımsız bir ölçüt daha kullanıldı: hatasız çalışan her mutantın ana durumda bıraktığı veritabanının tamamı "
      "(düzeneğin yok saydığı zaman damgası ve serbest metin sütunları dışında) referansın bıraktığıyla karşılaştırıldı. "
      "Bu, düzeneğin alternatif durumlarda kullandığı karşılaştırmanın aynısıdır ve sözleşmeye bakmaz.", "",
      "| | Karşılaştırılan | Kabul, veritabanı aynı | Kabul, veritabanı farklı | Ret, veritabanı aynı | Ret, veritabanı farklı | Uyuşma |", "|---|---|---|---|---|---|---|"]
for name, c in (("Yapılabilir", out["FEASIBLE"]["cross"]), ("Yapılamaz", out["INFEASIBLE"]["cross"]), ("Toplam", out["cross_all"])):
    L.append(f"| {name} | {c['compared']} | {c['accept__same']} | {c['accept__different']} | {c['reject__same']} | {c['reject__different']} | "
             f"{c['agreement'][0]}/{c['agreement'][1]} (%{str(c['agreement'][2]).replace('.', ',')}) |")
L += ["", "- *Kabul, veritabanı farklı*: altı denetimin kaçırdığı fark (sözleşmenin sabitlemediği bir satır ya da sütun). Yanlış kabul adayıdır.",
      "- *Ret, veritabanı aynı*: son veritabanı referansla aynı olduğu hâlde ret. Yanlış ret adayıdır; ama denetimler bilerek son durumdan daha "
      "sıkı olabilir (örneğin etkilenen satır sayısı: bir satırı aynı değerle yeniden yazan işlem son durumu değiştirmez ama fazladan satıra dokunur).", "",
      "## Aileye göre (yapılabilir istekler)", ""] + HEAD
L += [row(f, t) for f, t in out["FEASIBLE"]["by_family"].items()]
L += ["", "## Sınırlar", "",
      "- Bu bir insan denetimi değildir; referans SQL'in kendisinin doğru olduğunu göstermez. Ölçülen şey, düzeneğin referansa çok benzeyen hatalı işlemleri ayırma gücüdür.",
      "- Ayırt edilemeyen mutantların bir kısmı eşdeğerdir (hiçbir veritabanı durumunda fark yaratmaz); kaçının eşdeğer olduğu ölçülmedi. "
      "Bu yüzden ret oranı, düzeneğin gerçek hataları yakalama oranının alt sınırıdır.",
      "- Mutantlar tek değişiklikli ve referansa yakındır; modellerin yaptığı hataların dağılımını temsil etmez.",
      "- İstek ve işleç başına sınır konduğu için uzun referanslardan üretilen mutantların yalnızca bir örneği çalıştırıldı (seçim sabit tohumla, yeniden üretilebilir)."]
open(f"{D}/summary.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(json.dumps({k: out[k] for k in ("families", "reference_transactions", "references_accepted_in_main_state", "generated_before_cap", "all", "cross_all")}, indent=1))
for cat in CATS:
    print(cat, json.dumps(out[cat]["total"]), json.dumps(out[cat]["cross"]))
print("INFEASIBLE changed:", ch)
