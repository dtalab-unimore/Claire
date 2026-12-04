import io
import json
import re

import pandas as pd
from django.conf import settings

from .methods import openaimodel
from .models import Activity, Dataset
from .prompts.generation_new import (chat_prompt, first_message, fix_message, give_up_message,
                                     material_message, no_material_message)
from .validation import validate_dataset

ATTEMPTS = 3  # LLM replies for each teacher message
MODEL = "gpt-5-mini"
FILES = ("phases", "criteria", "interaction", "logic")


def new_lesson():
    """A lesson is the material, the chat and the rows of the four Excel files. It is kept in the session."""
    first = json.dumps({"messaggio": first_message, "fase": None}, ensure_ascii=False)
    return {"material": "", "messages": [{"role": "assistant", "content": first}], "tables": {name: [] for name in FILES}}


def read_json(reply):
    return json.loads(reply[reply.index("{"):reply.rindex("}") + 1])


def split_sentences(material):
    """Cut after the punctuation and at the end of each line. Joined together, the sentences give the material back."""
    return re.split(r'(?<=[.!?…»”"])(?=\s)|(?<=\S)(?=\s*\n)', material)


def log(entry):
    with open(settings.BASE_DIR / "generation_log.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def answer(lesson, text):
    """Add the teacher's message and let the LLM answer.
    A phase written by the LLM is checked: if correct it is added, otherwise the LLM gets the errors and tries again."""
    lesson["messages"].append({"role": "user", "content": text})
    sentences = split_sentences(lesson["material"])
    numbered = "\n".join(f"{i}. {s.strip()}" for i, s in enumerate(sentences, 1))
    material = material_message.format(material=numbered) if lesson["material"].strip() else no_material_message
    for _ in range(ATTEMPTS):
        prompt = [{"role": "system", "content": chat_prompt}, {"role": "system", "content": material}]
        reply = openaimodel.query(prompt + lesson["messages"], model_name=MODEL)
        lesson["messages"].append({"role": "assistant", "content": reply})
        phase = None
        try:
            phase = read_json(reply)["fase"]
            if not phase:
                log({"reply": reply})
                return  # a question or a comment for the teacher
            rows = to_rows(phase, len(lesson["tables"]["phases"]) + 1, sentences)
            errors = check(rows, lesson)
        except Exception as error:  # the reply is not the expected format
            errors = [f"{type(error).__name__}: {error}"]
        log({"reply": reply, "errors": errors})
        if not errors:
            for name in FILES:
                lesson["tables"][name] += rows[name]
            return
        name = phase.get("nome") if isinstance(phase, dict) else "nuova"
        lesson["messages"].append({"role": "system", "content": fix_message.format(phase=name, errors="\n".join(errors))})
    give_up = give_up_message.format(errors="\n".join(errors))
    lesson["messages"].append({"role": "assistant", "content": json.dumps({"messaggio": give_up, "fase": None}, ensure_ascii=False)})


def to_rows(phase, number, sentences):
    """Turn the phase written by the LLM (in the teacher's terms) into the rows of the four Excel files."""
    first, last = phase["frasi"]
    if not 1 <= first <= last <= len(sentences):
        raise ValueError(f"'frasi' deve essere tra 1 e {len(sentences)}")
    codes = {level["nome"]: f"L{i}" for i, level in enumerate(phase["livelli"], 1)}  # level name -> L1, L2, ...
    replies = {reply["nome"] for reply in phase["risposte_tutor"]} | {"fase successiva"}
    used_levels = set(phase["inizio"]) | {level for targets in phase["dopo"].values() for level in targets}
    used_replies = set(phase["inizio"].values()) | set(phase["dopo"]) | {t for targets in phase["dopo"].values() for t in targets.values()}
    if used_levels - set(codes) or used_replies - replies:
        raise ValueError(f"nomi scritti in modo diverso: {', '.join(sorted((used_levels - set(codes)) | (used_replies - replies)))}. "
                         f"Livelli: {', '.join(codes)}. Risposte del tutor: {', '.join(sorted(replies))}.")
    after = lambda reply, level: phase["dopo"].get(reply, {}).get(level)
    step = lambda target: "next" if target == "fase successiva" else target
    logic = []
    for level, reply in phase["inizio"].items():
        # The runtime starts the phase with the "Interazione Precedente" of the first row of each level.
        if after(reply, level) is None and phase["risposte_massime"] > 1:
            raise ValueError(f"manca cosa succede quando, dopo '{reply}', la risposta è '{level}'")
        logic.append({"Criterio": codes[level], "Interazione Precedente": reply, "Interazione": step(after(reply, level) or "next")})
    for reply, targets in phase["dopo"].items():
        for level, target in targets.items():
            if phase["inizio"].get(level) != reply:  # rows not written above
                logic.append({"Criterio": codes[level], "Interazione Precedente": reply, "Interazione": step(target)})
    rows = {
        "phases": [{"Nome": phase["nome"], "Obiettivo": phase["obiettivo"], "Descrizione": phase["istruzioni"],
                    "Input non modificabile": "".join(sentences[first - 1:last]).strip(),
                    "Numero interazioni massimo": phase["risposte_massime"]}],
        "criteria": [{"Nome": phase["criterio"], **{f"{codes[level['nome']]}-{part}": level[key]
                      for level in phase["livelli"] for part, key in (("titolo", "nome"), ("descrizione", "descrizione"))}}],
        "interaction": [{"Nome": reply["nome"], "Descrizione": reply["istruzioni"]} for reply in phase["risposte_tutor"]],
        "logic": logic,
    }
    return {name: [{**row, "Fase": number} for row in rows[name]] for name in FILES}


def check(rows, lesson):
    """Return the errors of a new phase, checked as if it were a lesson of one phase."""
    alone = {name: pd.DataFrame(rows[name]).assign(Fase=1) for name in FILES}
    errors, warnings = validate_dataset(alone)
    phase = f"fase '{rows['phases'][0]['Nome']}'"  # checked alone, so the validator calls it "fase 1"
    errors = [f"{name}: {message.replace('fase 1', phase)}" for name, message in errors + warnings]
    previous = lesson["tables"]["criteria"]
    if previous and len(previous[0]) != len(rows["criteria"][0]):
        errors.append(f"la fase deve avere {(len(previous[0]) - 2) // 2} livelli, come le fasi precedenti.")
    if errors:
        criteria = rows["criteria"][0]
        errors.append("Codici interni dei livelli, non parlarne all'insegnante: " + ", ".join(f"{key[:-7]} = {name}" for key, name in criteria.items() if key.endswith("-titolo")))
    return errors


def visible(lesson):
    """The messages shown to the teacher, as (role, text)."""
    shown, messages = [], lesson["messages"]
    for i, message in enumerate(messages):
        rejected = i + 1 < len(messages) and messages[i + 1]["role"] == "system"  # a reply that the check refused
        if message["role"] == "user":
            shown.append(("user", message["content"]))
        elif message["role"] == "assistant" and not rejected:
            try:
                shown.append(("assistant", read_json(message["content"])["messaggio"]))
            except (ValueError, KeyError, TypeError):
                shown.append(("assistant", message["content"]))
    return shown


def save_lesson(lesson, group, name, description):
    """Check the whole lesson and, if it is correct, save it as an activity. Return the errors."""
    if not lesson["tables"]["phases"]:
        return ["Nessuna fase completata."]
    tables = {name: pd.DataFrame(rows) for name, rows in lesson["tables"].items()}
    errors = [f"{name}: {message}" for name, message in validate_dataset(tables)[0]]
    if errors:
        return errors
    files = {}
    for file, table in tables.items():
        output = io.BytesIO()
        table.to_excel(output, index=False)
        files[file] = output.getvalue()
    activity = Activity.objects.create(name=name, description=description, text=lesson["material"], group_id=group)
    Dataset.objects.create(activity=activity, **files)
    log({"activity": activity.id, **lesson})
    return []
