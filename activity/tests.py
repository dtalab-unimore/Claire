from django.test import TestCase

# Create your tests here.

import pandas as pd
from django.conf import settings
from django.test import SimpleTestCase

from .validation import validate_dataset
from .library import fill_texts, list_items, load_item, describe_item, read_tables

FILES = {"phases": "Phases", "criteria": "criteria", "interaction": "interaction", "logic": "Logic"}


class ValidationTests(SimpleTestCase):
    def load(self, lang="it"):
        return {n: pd.read_excel(settings.BASE_DIR / f"agents/{lang}/{f}_{lang}.xlsx") for n, f in FILES.items()}

    def test_shipped_files_have_no_errors(self):
        for lang in ("it", "eng"):
            self.assertEqual(validate_dataset(self.load(lang))[0], [])

    def test_broken_cells_are_errors(self):
        for name, column, value in [
            ("phases", "Fase", 9), ("phases", "Numero interazioni massimo", 0), ("phases", "Input non modificabile", None),
            ("criteria", "Fase", 2), ("criteria", "L1-descrizione", None), ("interaction", "Nome", "next"),
            ("logic", "Fase", 99), ("logic", "Interazione Precedente", "Inesistente"),
        ]:
            with self.subTest(file=name, column=column):
                tables = self.load()
                tables[name].loc[0, column] = value
                self.assertTrue(validate_dataset(tables)[0])

    def test_library_items_are_valid(self):
        for item in list_items():
            with self.subTest(item=item):
                describe_item(item)
                files = load_item(item)
                texts = ["Testo"] * len(read_tables(files)["phases"])
                self.assertEqual(validate_dataset(read_tables(fill_texts(files, texts)))[0], [])