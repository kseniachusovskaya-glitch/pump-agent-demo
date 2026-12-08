"""Слой языковой модели (подключаемый).

Модель используется только для извлечения параметров из свободного текста:
подбор и цены всегда считаются по каталогу и правилам, поэтому модель не может
«выдумать» насос или цену.

Подключение через OpenAI-совместимый API (его поддерживают YandexGPT в Yandex Cloud,
локальные модели через vLLM / Ollama, а также GigaChat через совместимый шлюз):

    export LLM_BASE_URL="https://.../v1"
    export LLM_API_KEY="..."
    export LLM_MODEL="..."

Если переменные не заданы, используется rule_based_extract().
"""
import json, os, urllib.request

PROMPT = """Ты инженер по насосному оборудованию. Извлеки из письма параметры подбора
и верни ТОЛЬКО JSON со следующими полями (если значения нет в тексте — null, ничего не придумывай):
q_m3h (число, м3/ч; л/с умножь на 3.6), h_m (число, м; если даны давления в барах —
(выход − вход) × 10.2), inlet_m, purpose ("повышение давления" | "пожаротушение"),
medium, t_max, pumps_work, pumps_reserve, voltage ("220" | "380"), object, city, contact,
notes (список строк: какие пересчёты сделал).

Письмо:
---
{text}
---"""


def llm_available():
    return all(os.getenv(k) for k in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"))


def llm_extract(text: str) -> dict:
    body = {
        "model": os.environ["LLM_MODEL"],
        "temperature": 0,
        "messages": [{"role": "user", "content": PROMPT.format(text=text)}],
    }
    req = urllib.request.Request(
        os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.environ['LLM_API_KEY']}",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        content = json.load(r)["choices"][0]["message"]["content"]
    start, end = content.find("{"), content.rfind("}")
    data = json.loads(content[start:end + 1])
    data = {k: v for k, v in data.items() if v not in (None, "", [])}
    data["source"] = "llm:" + os.environ["LLM_MODEL"]
    data.setdefault("notes", [])
    return data
