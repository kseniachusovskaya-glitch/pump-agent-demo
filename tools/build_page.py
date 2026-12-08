"""Собирает page/index.html: вставляет каталог и примеры заявок в шаблон."""
import csv, json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
rows = list(csv.DictReader(open(root / "data/catalog.csv", encoding="utf-8")))
for r in rows:
    for k in ("pumps_work", "pumps_reserve", "lead_days", "price_rub"): r[k] = int(r[k])
    for k in ("q_max", "h0", "p_kw", "t_max"): r[k] = float(r[k])
names = {"01": "ЖК, полное письмо", "02": "Бизнес-центр, неполное", "03": "Опросный лист, пожаротушение", "04": "Почти без данных"}
ex = [{"name": names.get(p.name[:2], p.stem), "text": p.read_text(encoding="utf-8")} for p in sorted((root / "examples").glob("*.txt"))]
html = (root / "page/template.html").read_text(encoding="utf-8")
html = html.replace("__CATALOG__", json.dumps(rows, ensure_ascii=False)).replace("__EXAMPLES__", json.dumps(ex, ensure_ascii=False).replace("</", "<\\/"))
(root / "page/index.html").write_text(html, encoding="utf-8")
print("ok", len(html))
