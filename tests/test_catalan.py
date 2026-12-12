# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Catalan routing, prose masking and wording in context."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scorer"))
import slop_score  # noqa: E402


class Catalan(unittest.TestCase):
    def test_catalan_report_with_many_shared_articles(self):
        text = (
            "La reforma del passeig del port començarà al gener. Segons la previsió del govern municipal, "
            "només hi haurà un carril en servei fins al març. La primera fase de les obres va acabar en "
            "menys de dos mesos. Els veïns dels carrers del centre també van demanar més aparcaments "
            "per als residents."
        )
        self.assertEqual(slop_score.localise(["writing"], text), ["writing-ca"])
        self.assertEqual(slop_score.score_text(text, "writing-ca")["score"], 0)

    def test_spanish_report_keeps_its_own_rules(self):
        text = (
            "La reforma del paseo del puerto va a empezar en enero. Según la previsión del gobierno "
            "municipal, solo habrá un carril en servicio hasta marzo. La primera fase de las obras "
            "terminó en menos de dos meses. Los vecinos del centro van a pedir más plazas de "
            "aparcamiento para los residentes."
        )
        self.assertEqual(slop_score.localise(["writing"], text), ["writing-es"])

    def test_short_explicit_review_with_normalisation_and_code(self):
        text = (
            "A dia d’avui, el visor admet fitxers SVG.\n"
            "A nivell te\u0300cnic, encara queda feina.\n"
            "Evita `llibreria de Python` en aquest manual."
        )
        report = slop_score.score_text(text, "writing-ca")
        self.assertEqual([(hit["id"], hit["examples"][0]["line"]) for hit in report["findings"]],
                         [("CA001", 1), ("CA005", 2)])

    def test_everyday_senses_of_technical_words(self):
        text = (
            "La llibreria del barri ven manuals de JavaScript. Les prestatgeries suporten el pes "
            "dels llibres. Al taller de demà llegirem fitxers CSV amb la biblioteca de Python."
        )
        self.assertEqual(slop_score.score_text(text, "writing-ca")["findings"], [])
