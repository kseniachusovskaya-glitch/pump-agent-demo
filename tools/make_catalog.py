"""Генерирует вымышленный каталог насосных станций data/catalog.csv.
Все модели, характеристики и цены условные, для демонстрации."""
import csv, pathlib

# одиночные насосы: код, Qmax м3/ч, H0 (напор при нулевом расходе) м, P кВт, цена насоса руб
PUMPS = [
    ("V3", 5, 60, 1.1, 68000),
    ("V5", 8, 75, 2.2, 89000),
    ("V10", 15, 90, 4.0, 132000),
    ("V15", 22, 85, 5.5, 168000),
    ("V20", 30, 95, 7.5, 214000),
    ("V32", 45, 80, 11.0, 287000),
    ("V45", 65, 70, 15.0, 356000),
]
rows = []
for code, qmax, h0, p, price in PUMPS:
    for work in (1, 2, 3):
        rows.append(dict(
            model=f"АСД-П {work + 1}/{code}", series="АСД-П",
            purpose="повышение давления", pumps_work=work, pumps_reserve=1,
            q_max=qmax * work, h0=h0, p_kw=p,
            voltage="220/380" if p <= 2.2 else "380", t_max=70,
            control="ЧРП на каждый насос",
            price_rub=round((150000 + price * (work + 1) * 1.15 + p * 9000 * (work + 1)) / 1000) * 1000,
            lead_days=10 if work < 3 else 20,
        ))
    if p >= 4.0:
        rows.append(dict(
            model=f"АСД-ПЖ 2/{code}", series="АСД-ПЖ",
            purpose="пожаротушение", pumps_work=1, pumps_reserve=1,
            q_max=qmax, h0=h0, p_kw=p, voltage="380", t_max=40,
            control="шкаф пожарной автоматики, АВР",
            price_rub=round((210000 + price * 2 * 1.2) / 1000) * 1000,
            lead_days=15,
        ))
out = pathlib.Path(__file__).resolve().parent.parent / "data" / "catalog.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(f"{len(rows)} моделей -> {out}")
