"""Сборка черновика коммерческого предложения (DOCX) по шаблону."""
from datetime import date
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

COMPANY = {
    "name": "ООО «АкваСтанция-Демо»",
    "details": "Вымышленная компания для демонстрации · г. Казань · +7 (000) 000-00-00 · info@example.ru",
}
VAT = 0.22  # НДС 22% (с 01.01.2026)
STANDARD_SET = [
    "Насосы вертикальные многоступенчатые (нерж. сталь)",
    "Коллекторы всасывающий и напорный (AISI 304)",
    "Запорная арматура и обратные клапаны на каждом насосе",
    "Датчики давления, мембранный бак",
    "Шкаф управления",
    "Рама, виброопоры, пусконаладка по согласованию",
]


def _rub(x):
    return f"{x:,.0f}".replace(",", " ") + " ₽"


def build_offer(params, variants, path, number="ДЕМО-001"):
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10)
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2)

    h = doc.add_paragraph(); r = h.add_run(COMPANY["name"]); r.bold = True; r.font.size = Pt(14)
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
    d = doc.add_paragraph(COMPANY["details"]); d.runs[0].font.size = Pt(8)

    t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run(f"КОММЕРЧЕСКОЕ ПРЕДЛОЖЕНИЕ № {number} от {date.today():%d.%m.%Y}")
    r.bold = True; r.font.size = Pt(13)
    w = doc.add_paragraph(); w.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = w.add_run("ЧЕРНОВИК — требует проверки инженером"); r.italic = True
    r.font.color.rgb = RGBColor(0xC0, 0x00, 0x00)

    if params.get("contact"):
        doc.add_paragraph(f"Кому: {params['contact']}")
    if params.get("object"):
        doc.add_paragraph(f"Объект: {params['object']}")

    doc.add_heading("1. Исходные данные", level=2)
    rows = [
        ("Назначение", params.get("purpose")),
        ("Расход Q", f"{params.get('q_m3h')} м³/ч"),
        ("Требуемый напор станции H", f"{params.get('h_station_m')} м"),
        ("Среда / температура", f"{params.get('medium')}, до {params.get('t_max')} °C"),
        ("Схема", f"{params['pumps_work']} раб. + {params['pumps_reserve']} рез." if params.get("pumps_work")
         else "не указана — предложены варианты"),
        ("Питание", f"{params.get('voltage')} В"),
    ]
    tb = doc.add_table(rows=0, cols=2); tb.style = "Light Grid Accent 1"
    for k, v in rows:
        c = tb.add_row().cells; c[0].text = k; c[1].text = str(v)

    doc.add_heading("2. Предлагаемое оборудование", level=2)
    tb = doc.add_table(rows=1, cols=6); tb.style = "Light Grid Accent 1"
    for c, txt in zip(tb.rows[0].cells, ["№", "Модель", "Схема", "Рабочая точка", "Срок", "Цена с НДС"]):
        c.text = txt
    for i, v in enumerate(variants, 1):
        c = tb.add_row().cells
        c[0].text = str(i)
        c[1].text = f"{v['model']}\n{v['control']}"
        c[2].text = f"{v['pumps_work']}+{v['pumps_reserve']}, {v['p_kw']} кВт/насос"
        c[3].text = f"{params['q_m3h']} м³/ч × {v['h_at_q']} м\n(запас {v['margin_pct']}%, загрузка {v['load_pct']}%)"
        c[4].text = f"{v['lead_days']} раб. дн."
        c[5].text = _rub(v["price_rub"])
    best = variants[0]
    p = doc.add_paragraph()
    p.add_run(f"Рекомендуемый вариант: {best['model']}. ").bold = True
    p.add_run(f"Цена без НДС: {_rub(best['price_rub'] / (1 + VAT))}, НДС 22%: "
              f"{_rub(best['price_rub'] - best['price_rub'] / (1 + VAT))}.")

    doc.add_heading("3. Комплектация", level=2)
    for item in STANDARD_SET:
        doc.add_paragraph(item, style="List Bullet")

    doc.add_heading("4. Условия", level=2)
    for item in ["Цены действительны 14 календарных дней.",
                 f"Доставка: {params.get('city') or 'уточняется'}.",
                 "Оплата: 50% предоплата, 50% по готовности к отгрузке.",
                 "Гарантия: 24 месяца с даты ввода в эксплуатацию."]:
        doc.add_paragraph(item, style="List Bullet")
    doc.save(path)
