import json
import re
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
from django.conf import settings

from .methods import openaimodel
from .prompts.generation import details_prompt, phases_prompt
from .validation import validate_dataset

ATTEMPTS = 3
MODEL = "gpt-5-mini"  # only for creating lessons; the chat keeps its own models

def ask(prompt, check):
    """Ask the LLM for a JSON. If check finds a mistake, ask again and explain the mistake."""
    messages = [{"role": "user", "content": prompt}]
    for _ in range(ATTEMPTS):
        reply, error = openaimodel.query(messages, model_name=MODEL), ""
        try:
            return check(json.loads(reply[reply.index("{"):reply.rindex("}") + 1]))
        except Exception as e:
            error = f"{type(e).__name__}: {e}"
        finally:
            with open(settings.BASE_DIR / "generation_log.jsonl", "a", encoding="utf-8") as log:
                log.write(json.dumps({"messages": messages, "reply": reply, "error": error}, ensure_ascii=False) + "\n")
        messages = messages + [{"role": "assistant", "content": reply},
                               {"role": "user", "content": f"Correggi questi errori e riscrivi tutto il JSON: {error}"}]
    raise ValueError(f"Non sono riuscito a generare la lezione. {error}")

def generate_phases(goal, framework, material):
    sentences = re.split(r'(?<=[.!?…»”"])(?=\s)|(?<=\S)(?=\s*\n)', material)  # joined together, they give the material back

    def check(answer):
        rows = []
        for number, phase in enumerate(answer["phases"], 1):
            first, last = phase["Testo"]
            if not 1 <= first <= last <= len(sentences):
                raise ValueError(f"fase {number}: Testo deve essere tra 1 e {len(sentences)}")
            rows.append({
                "Fase": number, "Nome": phase["Nome"], "Obiettivo": phase["Obiettivo"], "Descrizione": phase["Descrizione"],
                "Input non modificabile": "".join(sentences[first - 1:last]).strip(),
                "Numero interazioni massimo": int(phase["Numero interazioni massimo"]),
            })
        return pd.DataFrame(rows)

    numbered = "\n".join(f"{i}. {s.strip()}" for i, s in enumerate(sentences, 1))
    return ask(phases_prompt.format(goal=goal, framework=framework, material=numbered), check)

def generate_details(goal, framework, phases, num_levels):
    """Generate criteria, interaction and logic, one phase at a time (in parallel)."""
    levels = [f"L{n}-{part}" for n in range(1, num_levels + 1) for part in ("titolo", "descrizione")]

    def generate(phase):
        def check(answer):
            # Each phase is checked as if it were a lesson of one phase.
            tables = {name: pd.DataFrame(answer[name]) for name in ("criteria", "interaction", "logic")}
            tables["criteria"] = tables["criteria"][["Nome"] + levels]
            for table in tables.values():
                table.insert(0, "Fase", 1)
            errors, warnings = validate_dataset({"phases": pd.DataFrame([{**phase, "Fase": 1}]), **tables})
            if errors + warnings:
                raise ValueError("; ".join(f"{name}: {message}" for name, message in errors + warnings))
            return {name: table.assign(Fase=phase["Fase"]) for name, table in tables.items()}

        return ask(details_prompt.format(
            goal=goal, framework=framework, names=", ".join(phases["Nome"]),
            phase=json.dumps(phase, ensure_ascii=False, indent=1),
            levels=", ".join(f'"{level}": "..."' for level in levels),
            max_interactions=phase["Numero interazioni massimo"],
        ), check)

    with ThreadPoolExecutor() as pool:
        results = list(pool.map(generate, phases.to_dict("records")))
    return {"phases": phases, **{name: pd.concat([r[name] for r in results]) for name in ("criteria", "interaction", "logic")}}