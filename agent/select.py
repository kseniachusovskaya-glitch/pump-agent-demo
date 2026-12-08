"""Подбор насосной станции по каталогу и правилам."""
import csv
from pathlib import Path
from . import rules

CATALOG = Path(__file__).resolve().parent.parent / "data" / "catalog.csv"


def load_catalog(path=CATALOG):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("pumps_work", "pumps_reserve", "lead_days", "price_rub"):
            r[k] = int(r[k])
        for k in ("q_max", "h0", "p_kw", "t_max"):
            r[k] = float(r[k])
    return rows


def complete_params(p: dict):
    """Отмечает недостающие данные, подставляет значения по умолчанию."""
    p = dict(p)
    missing, assumed, questions = [], [], []
    for k, label in rules.REQUIRED.items():
        if p.get(k) is None:
            missing.append(label)
            questions.append(label + "?")
    for k, (default, question) in rules.DEFAULTS.items():
        if p.get(k) is None:
            if default is not None:
                p[k] = default
                if question:
                    assumed.append(f"{question} → принято: {default}")
            if question:
                questions.append(question)
    if p.get("inlet_m") and p.get("h_m") and p.get("purpose") == "пожаротушение":
        p["h_station_m"] = round(p["h_m"] - p["inlet_m"], 1)
        assumed.append(f"Напор станции = требуемый напор − подпор = {p['h_m']} − {p['inlet_m']} = "
                       f"{p['h_station_m']} м (проверить инженеру)")
    else:
        p["h_station_m"] = p.get("h_m")
    return p, missing, assumed, questions


def select(p: dict, catalog=None, top=3):
    catalog = catalog or load_catalog()
    q, h = p.get("q_m3h"), p.get("h_station_m")
    if not q or not h:
        return []
    found = []
    for r in catalog:
        why_not = None
        if r["purpose"] != p["purpose"]:
            continue
        if p.get("pumps_work") and r["pumps_work"] != p["pumps_work"]:
            continue
        if p.get("pumps_reserve") and r["pumps_reserve"] != p["pumps_reserve"]:
            continue
        if float(p.get("t_max") or 20) > r["t_max"]:
            continue
        if str(p.get("voltage")) not in r["voltage"].split("/"):
            continue
        if q > r["q_max"] * rules.Q_LOAD_MAX:
            continue
        h_at_q = rules.station_head(r, q)
        margin = h_at_q / h
        if not (rules.H_MARGIN_MIN <= margin <= rules.H_MARGIN_MAX):
            continue
        score = abs(margin - rules.TARGET_MARGIN) + r["price_rub"] / 1e7
        found.append({**r, "h_at_q": round(h_at_q, 1), "margin_pct": round((margin - 1) * 100),
                      "load_pct": round(q / r["q_max"] * 100), "score": score})
    found.sort(key=lambda x: x["score"])
    if not p.get("pumps_work"):  # схема не задана — показываем разные варианты
        seen, uniq = set(), []
        for x in found:
            if x["pumps_work"] not in seen:
                seen.add(x["pumps_work"]); uniq.append(x)
        found = uniq + [x for x in found if x not in uniq]
    return found[:top]
