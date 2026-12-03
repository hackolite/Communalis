import tempfile
import unittest
from pathlib import Path

from reportlab.graphics.shapes import Drawing
from reportlab.platypus import Paragraph, Preformatted, Table

from build_book import (
    ANNEX_SOURCES,
    SOURCES,
    TECHNICAL_SOURCES,
    build_table,
    parse_source,
    register_fonts,
    styles,
)


class BookLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_fonts()

    def parse(self, text):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.txt"
            source.write_text(text, encoding="utf-8")
            return parse_source(source, styles(), 480)

    def test_heading_hierarchy_and_separators(self):
        story = self.parse(
            "PARTIE A — PRÉPARER\n\nCHAPITRE 1 — DIAGNOSTIC\n"
            "=================\n\n1.1 — Méthode\n"
        )
        headings = [item for item in story if isinstance(item, Paragraph)]
        self.assertEqual([item.style.name for item in headings],
                         ["PartHeading", "ChapterHeading", "SubHeading"])
        self.assertEqual(headings[0].toc_level, 0)
        self.assertEqual(headings[1].toc_level, 1)

    def test_method_volume_comes_first_and_annexes_last(self):
        self.assertEqual(SOURCES[0], "Livre_Introduction.txt")
        self.assertEqual(SOURCES[1], "Livre_Partie_A.txt")
        self.assertEqual(TECHNICAL_SOURCES[0], "Livre_Partie_C.txt")
        self.assertEqual(len(TECHNICAL_SOURCES), 3)
        self.assertEqual(ANNEX_SOURCES, ("Livre_Annexes.txt",))
        self.assertEqual(SOURCES[-1], ANNEX_SOURCES[0])

    def test_title_block_is_stripped_and_plan_is_a_chapter(self):
        story = self.parse(
            "PENSER L'ESPACE, DÉPLOYER LE RÉEL\n"
            "La méthode Spatial Intelligence : de l'atelier au terrain\n\n"
            "PLAN DU LIVRE\n\nPARTIE B — LA MÉTHODE D'ATELIER\n\n"
            "CHAPITRE 5 — CONCEVOIR L'ATELIER\n"
        )
        headings = [item for item in story if isinstance(item, Paragraph)]
        self.assertEqual([item.style.name for item in headings],
                         ["ChapterHeading", "PartHeading", "ChapterHeading"])
        self.assertEqual([item.toc_level for item in headings], [0, 0, 1])

    def test_box_drawing_is_not_a_table(self):
        story = self.parse("  Début → contrôle\n  │       ↓\n  └── résultat\n")
        self.assertEqual(sum(isinstance(item, Preformatted) for item in story), 1)
        self.assertFalse(any(isinstance(item, Table) for item in story))
        diagram = next(item for item in story if isinstance(item, Preformatted))
        self.assertEqual(diagram.style.fontName, "Book-Mono")

    def test_wide_table_with_long_cells_becomes_labelled_fields(self):
        prose = "Une phrase de description assez longue pour dépasser la limite " * 3
        table = build_table(
            ["Maillon | Électronique | Software | Design | Risque",
             f"Énergie | {prose} | {prose} | {prose} | {prose}"], 480)
        cells = [[cell.getPlainText() if isinstance(cell, Paragraph) else cell
                  for cell in row] for row in table._cellvalues]
        self.assertEqual([row[0] for row in cells[:5]],
                         ["Maillon", "Électronique", "Software", "Design", "Risque"])
        self.assertEqual(len(table._colWidths), 2)

    def test_compact_matrix_keeps_its_columns(self):
        table = build_table(["Nom | État | Date | Source", "Lab | Prévu | 2026 | registre"], 480)
        cells = [[cell.getPlainText() if isinstance(cell, Paragraph) else cell
                  for cell in row] for row in table._cellvalues]
        self.assertEqual(cells, [["Nom", "État", "Date", "Source"],
                                 ["Lab", "Prévu", "2026", "registre"]])
        self.assertEqual(len(table._colWidths), 4)

    def test_wrapped_source_table_preserves_columns(self):
        table = build_table(
            ["Phase | Travail | Livrable | Décision",
             "1 | Écouter | Diagnostic |",
             "    Le besoin est-il défini ?",
             "2 | Vérifier les moyens |",
             "    Budget | Peut-on poursuivre ?"], 480
        )
        values = [cell.getPlainText() for row in table._cellvalues
                  for cell in row if isinstance(cell, Paragraph)]
        self.assertIn("Le besoin est-il défini ?", values)
        self.assertIn("Budget", values)
        self.assertIn("Peut-on poursuivre ?", values)

    def test_markdown_table_drops_separator(self):
        table = build_table(["| Champ | Valeur |", "|---|---|", "| Site | Place du marché |"], 480)
        self.assertEqual(len(table._cellvalues), 2)
        self.assertEqual(len(table._colWidths), 2)
        self.assertEqual(table.repeatRows, 1)

    def test_bibliographic_link_stays_with_reference(self):
        story = self.parse("• Lewis et al., RAG :\n  https://arxiv.org/abs/2005.11401\n")
        paragraphs = [item for item in story if isinstance(item, Paragraph)]
        self.assertEqual(len(paragraphs), 1)
        self.assertIn("https://arxiv.org/abs/2005.11401", paragraphs[0].getPlainText())


    def test_form_lines_become_fill_in_table(self):
        story = self.parse(
            "Fiche de test\n\nVersion du service : [à compléter]\n"
            "Décision produit : conserver / corriger\n"
        )
        labels = [item for item in story if isinstance(item, Paragraph)]
        self.assertEqual(labels[0].style.name, "Label")
        form = next(item for item in story if isinstance(item, Table))
        self.assertEqual(len(form._cellvalues), 2)
        self.assertEqual(form._cellvalues[0][0].getPlainText(), "Version du service")

    def test_illustration_caption_embeds_vector_drawing(self):
        story = self.parse("Illustration 2.1 — La boucle terrain\n@boucle-terrain\n\nSuite.\n")
        drawings = [item for item in story if isinstance(item, Drawing)]
        self.assertEqual(len(drawings), 1)
        self.assertAlmostEqual(drawings[0].width, 480)
        index = story.index(drawings[0])
        self.assertIn("Illustration 2.1", story[index + 1].text)

    def test_illustration_with_unknown_key_fails_clearly(self):
        with self.assertRaisesRegex(ValueError, "Illustration sans clé valide"):
            self.parse("Illustration 1.1 — Inconnue\n@nexiste-pas\n")

    def test_caption_keeps_unindented_diagram(self):
        story = self.parse("Schéma 7.1 — Chemin\n\nQuestion\n   |\n   v\nRéponse\n")
        self.assertFalse(any(isinstance(item, Table) for item in story))
        caption = next(item for item in story if isinstance(item, Paragraph))
        self.assertEqual(caption.style.name, "Caption")
        self.assertEqual(sum(isinstance(item, Preformatted) for item in story), 1)

    def test_flowchart_schema_renders_as_vector_drawing(self):
        story = self.parse(
            "Schéma 2.1 — La boucle\n\n  flowchart LR\n    a[Capteur] --> b[Action]\n"
            "\nSuite.\n\n  flowchart TB\n    x --> y\n"
        )
        drawings = [item for item in story if isinstance(item, Drawing)]
        self.assertEqual(len(drawings), 2)
        self.assertFalse(any(isinstance(item, Preformatted) for item in story))
        caption = story[story.index(drawings[0]) + 1]
        self.assertEqual(caption.style.name, "Caption")
        self.assertIn("Schéma 2.1", caption.text)

    def test_captioned_schema_table_allows_plus_and_v_in_words(self):
        story = self.parse(
            "Schéma 8.1 — Journée\n\nHeures | Service\nmidi | consultation + travaux\n"
        )
        self.assertTrue(any(isinstance(item, Table) for item in story))
        self.assertFalse(any(isinstance(item, Preformatted) for item in story))

    def test_invalid_flowchart_fails_clearly(self):
        with self.assertRaisesRegex(ValueError, "Schéma illisible"):
            self.parse("Schéma 1.1 — Cassé\n\n  flowchart LR\n    a -->\n")

    def test_underlined_line_is_subheading_and_part_tagline(self):
        story = self.parse(
            "PARTIE D — CONNECTER\n\nObserver sans confondre\n=====\n\n"
            "Partir d'une tâche\n------\n\nTexte.\n"
        )
        headings = [item for item in story if isinstance(item, Paragraph)]
        self.assertEqual(headings[0].subtitle, "Observer sans confondre")
        self.assertEqual(headings[1].style.name, "SubHeading")
        self.assertEqual(headings[2].getPlainText(), "Texte.")


if __name__ == "__main__":
    unittest.main()
