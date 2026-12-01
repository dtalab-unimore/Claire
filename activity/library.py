import io

import pandas as pd
from django.conf import settings
from django.http import Http404
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE

LIBRARY = settings.BASE_DIR / "library"
FILES = ("phases", "criteria", "interaction", "logic")


def list_items():
    """A library item is a folder with description.txt and the four Excel files."""
    return sorted(path.parent.name for path in LIBRARY.glob("*/description.txt"))


def load_item(item):
    if item not in list_items():  # also blocks paths such as "../.."
        raise Http404
    return {name: (LIBRARY / item / f"{name}.xlsx").read_bytes() for name in FILES}


def read_tables(files):
    return {name: pd.read_excel(io.BytesIO(data)) for name, data in files.items()}


def describe_item(item):
    tables = read_tables(load_item(item))
    phases = []
    for _, phase in tables["phases"].iterrows():
        interaction, criteria = (tables[n][tables[n]["Fase"] == phase["Fase"]] for n in ("interaction", "criteria"))
        levels = criteria[[c for c in criteria.columns if c.endswith("-titolo")]].iloc[0]
        phases.append({
            "name": phase["Nome"],
            "interactions": ", ".join(interaction["Nome"]),
            "criteria": f"{criteria['Nome'].iloc[0]} ({', '.join(levels)})",
        })
    description = (LIBRARY / item / "description.txt").read_text(encoding="utf-8")
    return {"name": item, "description": description, "phases": phases}


def fill_texts(files, texts):
    """Return the four files with the story texts written in the phases file."""
    filled = []
    for text in texts:  # an empty text repeats the previous one
        text = ILLEGAL_CHARACTERS_RE.sub("", text).replace("\r\n", "\n")
        filled.append(text or (filled[-1] if filled else ""))
    phases = read_tables(files)["phases"]
    phases["Input non modificabile"] = filled
    output = io.BytesIO()
    phases.to_excel(output, index=False)
    return {**files, "phases": output.getvalue()}