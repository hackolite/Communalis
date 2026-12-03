import unittest

from reportlab.graphics.shapes import Drawing

from build_book import register_fonts
from diagrams import DiagramError, parse, render


class FlowchartParsingTests(unittest.TestCase):
    def test_shapes_labels_and_edges(self):
        graph = parse(
            "flowchart LR\n"
            "  a([Départ]) -->|oui| b{Décision ?}\n"
            "  b -. retour .-> a\n"
            "  b ==> c[(Base<br/>séries)]:::cold\n"
            "  a & b --- d((Lieu))\n"
        )
        shapes = {key: node.shape for key, node in graph.nodes.items()}
        self.assertEqual(shapes, {"a": "stadium", "b": "decision",
                                  "c": "database", "d": "circle"})
        self.assertEqual(graph.nodes["c"].cls, "cold")
        edges = [(e.source, e.target, e.style, e.label) for e in graph.edges]
        self.assertIn(("a", "b", "solid", "oui"), edges)
        self.assertIn(("b", "a", "dotted", "retour"), edges)
        self.assertIn(("b", "c", "thick", ""), edges)
        self.assertEqual(sum(e.target == "d" for e in graph.edges), 2)

    def test_subgraph_direction_and_class(self):
        graph = parse(
            "flowchart TB\n"
            "  subgraph chaud [Boucle chaude]:::hot\n"
            "    direction LR\n"
            "    x --> y\n"
            "  end\n"
            "  y --> z\n"
        )
        cluster = graph.clusters["chaud"]
        self.assertEqual((cluster.title, cluster.direction, cluster.cls),
                         ("Boucle chaude", "LR", "hot"))
        self.assertEqual(graph.nodes["x"].parent, "chaud")
        self.assertEqual(graph.nodes["z"].parent, "")

    def test_errors_are_explicit(self):
        for source, message in (
            ("A --> B", "flowchart"),
            ("flowchart LR\n  a -->", "sans destination"),
            ("flowchart LR\n  end", "subgraph"),
            ("flowchart LR\n  class q hot", "inconnu"),
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(DiagramError, message):
                    parse(source)


class FlowchartRenderingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        register_fonts()

    def test_long_chain_with_feedback_fits_the_text_width(self):
        drawing = render(
            "flowchart LR\n"
            "  e[Énergie<br/>autonomie, solaire] --> c[Capteur] --> t[Transmission]\n"
            "  t --> m[Modèle] --> g[Trigger] --> a[Action<br/>voyant]\n"
            "  a -. effet mesuré sur le lieu .-> e\n",
            470,
        )
        self.assertIsInstance(drawing, Drawing)
        self.assertLessEqual(drawing.width, 470.01)
        self.assertGreater(drawing.height, 40)

    def test_top_down_is_taller_than_wide_for_a_chain(self):
        drawing = render("flowchart TB\n  a --> b --> c --> d\n", 470)
        x0, y0, x1, y1 = drawing.getBounds()
        self.assertGreater(y1 - y0, x1 - x0)


if __name__ == "__main__":
    unittest.main()
