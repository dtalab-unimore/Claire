from pandas.api.types import is_numeric_dtype

TEXT_COLUMNS = {
    "phases": ["Nome", "Obiettivo", "Descrizione", "Input non modificabile"],
    "criteria": ["Nome"],
    "interaction": ["Nome", "Descrizione"],
    "logic": ["Criterio", "Interazione", "Interazione Precedente"],
}


def excel_rows(mask):
    return ", ".join(str(i + 2) for i in mask.index[mask])


def validate_dataset(tables):
    """Return (errors, warnings), two lists of (file, message)."""
    errors, warnings = [], []
    num_phases = len(tables["phases"])
    num_levels = (len(tables["criteria"].columns) - 2) // 2  # same rule as apply_criteria
    if num_levels < 1:
        return [("criteria", "criteria must contain at least one level (columns L1-titolo and L1-descrizione, L2...).")], []
    levels = [f"l{n}" for n in range(1, num_levels + 1)]

    for name, df in tables.items():
        text = list(TEXT_COLUMNS[name])
        if name == "criteria":
            text += [f"{level.upper()}-{part}" for level in levels for part in ("titolo", "descrizione")]
        expected = ["Fase", *text] + (["Numero interazioni massimo"] if name == "phases" else [])
        if set(df.columns) != set(expected):
            errors.append((name, f"the columns must be: {', '.join(expected)}."))
            continue
        if not num_phases or set(df["Fase"]) != set(range(1, num_phases + 1)):
            errors.append((name, f"'Fase' must contain all and only the numbers from 1 to {num_phases} (rows of the phase file)."))
        for col in text:
            bad = ~df[col].map(lambda v: isinstance(v, str) and bool(v.strip())).astype(bool)
            if bad.any():
                errors.append((name, f"'{col}' empty or not textual, rows: {excel_rows(bad)}."))
        if name == "logic":
            df = df.assign(Criterio=df["Criterio"].astype(str).str.lower())  # apply_logic ignores case
        key = {"interaction": ["Fase", "Nome"], "logic": ["Fase", "Criterio", "Interazione Precedente"]}.get(name, ["Fase"])
        duplicated = df.drop_duplicates().duplicated(key)  # identical rows are harmless
        if duplicated.any():
            errors.append((name, f"{' + '.join(key)} repeated with diverse values, rows: {excel_rows(duplicated)}."))
        if name == "phases":
            limit = df["Numero interazioni massimo"]
            if not is_numeric_dtype(limit) or not ((limit >= 1) & (limit % 1 == 0)).all():
                errors.append((name, "'Numero interazioni massimo' must contain only integers greater than 0."))
    if errors:
        return errors, warnings

    limits = tables["phases"].set_index("Fase")["Numero interazioni massimo"]
    for phase in range(1, num_phases + 1):
        logic, interaction = (tables[n][tables[n]["Fase"] == phase] for n in ("logic", "interaction"))
        names, level = set(interaction["Nome"]), logic["Criterio"].str.lower()
        if "next" in names:
            errors.append(("interaction", f"fase {phase}: 'next' is a reserved name, don't use it in the interactions."))

        unknown = ~(level.isin(levels) & logic["Interazione"].isin(names | {"next"}) & logic["Interazione Precedente"].isin(names))
        if unknown.any():
            warnings.append(("logic", f"fase {phase}: level or interaction not defined, rows: {excel_rows(unknown)}."))

        # Follow every path a student can take, with the same rules as apply_logic.
        visited, current = set(), {None}
        for _ in range(int(limits[phase])):
            reached = set()
            for previous in current:
                for l in levels:
                    rows = logic[level == l]
                    if previous is not None:
                        rows = rows[rows["Interazione Precedente"] == previous]
                    if rows.empty:
                        warnings.append(("logic", f"fase {phase}: missing {l.upper()} after '{previous or 'start phase'}', "
                                                  "first row of the phase will be used."))
                        rows = logic
                    target = rows.iloc[0]["Interazione" if previous else "Interazione Precedente"]
                    if target in names:
                        reached.add(target)
                    elif target != "next" or previous is None:
                        errors.append(("logic", f"fase {phase}: '{target}' not defined in the interaction file."))
            current = reached - visited
            visited |= reached
        if names - visited:
            warnings.append(("interaction", f"fase {phase}: never reached: {', '.join(sorted(names - visited))}."))
    return errors, warnings