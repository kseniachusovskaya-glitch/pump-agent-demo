"""Демо ИИ-агента: заявка → параметры → подбор → черновик КП.

    python run.py examples/01_zhk_polnyi.txt          # одна заявка
    python run.py examples/*.txt                      # все примеры
    python run.py --pdf examples/*.txt                # плюс PDF (нужен LibreOffice)
"""
import json, subprocess, sys
from pathlib import Path
from agent.extract import rule_based_extract
from agent.llm import llm_available, llm_extract
from agent.select import complete_params, select
from agent.offer import build_offer

OUT = Path(__file__).resolve().parent / "output"


def process(path: Path, pdf=False):
    text = path.read_text(encoding="utf-8")
    raw = llm_extract(text) if llm_available() else rule_based_extract(text)
    params, missing, assumed, questions = complete_params(raw)
    variants = select(params)
    out = OUT / path.stem; out.mkdir(parents=True, exist_ok=True)

    lines = [f"# Заявка: {path.name}", "", f"Извлечение: {raw['source']}", "", "## Параметры"]
    for k, v in params.items():
        if k not in ("notes", "source"):
            lines.append(f"- {k}: {v}")
    if raw.get("notes"):
        lines += ["", "## Пересчёты"] + [f"- {n}" for n in raw["notes"]]
    if missing:
        lines += ["", "## ⛔ Не хватает для подбора"] + [f"- {m}" for m in missing]
    if assumed:
        lines += ["", "## ⚠ Принято по умолчанию (подтвердить)"] + [f"- {a}" for a in assumed]
    if variants:
        lines += ["", "## Варианты"]
        for v in variants:
            lines.append(f"- {v['model']}: {params['q_m3h']} м³/ч × {v['h_at_q']} м, запас {v['margin_pct']}%, "
                         f"загрузка {v['load_pct']}%, {v['price_rub']:,} ₽".replace(",", " "))
        build_offer(params, variants, out / "kp_draft.docx", number=f"ДЕМО-{path.stem[:2]}")
        if pdf:
            subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out),
                            str(out / "kp_draft.docx")], capture_output=True)
    else:
        lines += ["", "## Варианты", "- подбор невозможен, нужны данные от клиента"]

    if questions:
        q = ["Здравствуйте!", "", "Спасибо за запрос. Чтобы подобрать оборудование точно, уточните, пожалуйста:"]
        q += [f"{i}. {x}" for i, x in enumerate(questions, 1)]
        if variants:
            q += ["", "Предварительное предложение по имеющимся данным во вложении."]
        (out / "questions_to_client.txt").write_text("\n".join(q), encoding="utf-8")
    else:
        (out / "questions_to_client.txt").unlink(missing_ok=True)
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "result.json").write_text(json.dumps(
        {"params": params, "missing": missing, "assumed": assumed, "questions": questions,
         "variants": variants}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(lines)); print(f"\n→ {out}\n" + "=" * 60)


if __name__ == "__main__":
    args = sys.argv[1:]
    pdf = "--pdf" in args
    for a in [a for a in args if a != "--pdf"] or sorted(Path("examples").glob("*.txt")):
        process(Path(a), pdf=pdf)
