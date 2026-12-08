"""Извлечение параметров подбора из текста письма / опросного листа.

Два режима:
  * rule_based_extract() — регулярные выражения, работает без интернета и без ключей;
  * agent.llm.llm_extract() — то же через языковую модель (GigaChat, YandexGPT,
    локальная модель), результат сводится к той же структуре.
"""
import re

BAR_TO_M = 10.2  # 1 бар ≈ 10,2 м вод. ст.
NUM = r"(\d+(?:[.,]\d+)?)"


def _f(s):
    return float(s.replace(",", "."))


def _find(patterns, text):
    for p in patterns:
        m = re.search(p, text, re.I | re.S)
        if m:
            return m
    return None


def rule_based_extract(text: str) -> dict:
    t = text.replace("³", "3").replace(" ", " ")
    p = {"source": "rules", "notes": []}

    # --- Расход Q ---
    m = _find([rf"(?:расход|подач\w*|Q)[^\d\n]{{0,30}}?{NUM}\s*(м3/ч|м3/час|куб\w*|л/с)",
               rf"{NUM}\s*(м3/ч|м3/час|л/с)"], t)
    m2 = _find([rf"(?:расход|подач\w*)[^\n]{{0,30}}?(м3/ч|л/с)\s*:\s*{NUM}"], t)  # «Подача Q, л/с: 10»
    if m or m2:
        val, unit = (_f(m.group(1)), m.group(2).lower()) if m else (_f(m2.group(2)), m2.group(1).lower())
        if unit.startswith("л/с"):
            p["q_m3h"] = round(val * 3.6, 1)
            p["notes"].append(f"Расход {val} л/с пересчитан в {p['q_m3h']} м³/ч")
        else:
            p["q_m3h"] = val

    # --- Напор H ---
    m = _find([rf"(?:напор|H)[^\d\n]{{0,30}}?{NUM}\s*(?:м\b|м\.|м вод)",
               rf"(?<!под)напор[^\n:]{{0,20}},\s*м\s*:\s*{NUM}"], t)
    if m:
        p["h_m"] = _f(m.group(1))
    else:  # давление на вводе / на выходе в бар или атм
        pin = _find([rf"(?:на вводе|на входе|входное)[^\d\n]{{0,20}}?{NUM}\s*(?:бар|атм|кгс)"], t)
        pout = _find([rf"(?:на выходе|требуется|нужно)[^\d\n]{{0,20}}?{NUM}\s*(?:бар|атм|кгс)"], t)
        if pout:
            out_bar = _f(pout.group(1))
            in_bar = _f(pin.group(1)) if pin else 0.0
            p["h_m"] = round((out_bar - in_bar) * BAR_TO_M, 1)
            p["notes"].append(
                f"Напор рассчитан из давлений: ({out_bar} − {in_bar}) бар × 10,2 = {p['h_m']} м"
                + ("" if pin else " (давление на вводе не указано, принято 0)"))

    # --- Подпор на входе (если указан отдельно в метрах) ---
    m = _find([rf"подпор[^\d\n]{{0,25}}?{NUM}\s*м", rf"подпор[^\n:]{{0,20}},\s*м\s*:\s*{NUM}"], t)
    if m:
        p["inlet_m"] = _f(m.group(1))

    # --- Назначение ---
    if re.search(r"пожар|ВПВ|АУПТ|спринкл", t, re.I):
        p["purpose"] = "пожаротушение"
    elif re.search(r"повышени\w* давлени|ХВС|ГВС|хоз\w*[- ]питьев|водоснабжен", t, re.I):
        p["purpose"] = "повышение давления"

    # --- Среда и температура ---
    if re.search(r"питьев", t, re.I):
        p["medium"] = "питьевая вода"
    elif re.search(r"\bвода\b|\bводы\b", t, re.I):
        p["medium"] = "вода"
    m = _find([rf"температур\w*[^\d\n]{{0,30}}?(?:от\s*)?\+?{NUM}\s*(?:°?\s*C|°С|°)?\s*(?:до|–|-|—)\s*\+?{NUM}",
               rf"{NUM}\s*(?:–|-|—|до)\s*\+?{NUM}\s*°"], t)
    if m:
        p["t_max"] = _f(m.group(2))

    # --- Резервирование ---
    m = _find([r"(\d)\s*рабоч\w*\s*\+\s*(\d)\s*резерв", r"\b(\d)\s*\+\s*(\d)\b(?!\s*°)"], t)
    if m:
        p["pumps_work"], p["pumps_reserve"] = int(m.group(1)), int(m.group(2))

    # --- Питание ---
    m = re.search(r"\b(220|380|400)\s*В\b", t) or re.search(r"напряжени\w*[^\n:]*:\s*(220|380|400)", t, re.I)
    if m:
        p["voltage"] = m.group(1)

    # --- Объект и город ---
    m = _find([r"Объект:\s*([^\n]+)", r"(ЖК\s*«[^»]+»[^)\n]*)"], t)
    if m:
        p["object"] = m.group(1).strip().rstrip(".,")
    m = _find([r"\bг\.\s*([А-ЯЁ][а-яё]+(?:\s[А-ЯЁ][а-яё]+)?)"], t)
    if m:
        p["city"] = m.group(1)

    # --- Контакт ---
    m = _find([r"С уважением,?\s*\n\s*([^\n]+)", r"Контактное лицо:\s*([^\n]+)",
               r"\n\s*([А-ЯЁ][а-яё]+,\s*[^\n]+)\s*$"], t)
    if m:
        p["contact"] = m.group(1).strip()
    return p
