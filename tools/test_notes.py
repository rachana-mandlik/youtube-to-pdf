import unittest
from notes import chart, diagram, decode, excerpt


class NotesTests(unittest.TestCase):
    def test_graph(self):
        graph = chart("Participation rose from 12.5% to 25%.")
        self.assertIn("width:12.5%", graph)
        self.assertIn("width:25%", graph)
        self.assertFalse(chart("There are 52 weeks and 12 months."))
        self.assertFalse(chart("Growth went from 1% to 180%."))

    def test_diagram(self):
        data = dict(labels=["A < B", "Review"], diagram="parts")
        self.assertNotIn("→", diagram(data))
        data["diagram"] = "process"
        self.assertIn("→", diagram(data))
        self.assertIn("&lt;", diagram(data))
        self.assertFalse(diagram(dict(diagram="none")))

    def test_fallback(self):
        text = "A single short note."
        self.assertEqual(decode("null", text), excerpt(text))
        self.assertEqual(excerpt(text)["points"], [text])


if __name__ == "__main__":
    unittest.main()
