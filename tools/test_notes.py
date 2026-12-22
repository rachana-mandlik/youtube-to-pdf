import json
import unittest
from notes import compose, comparison, decode, flow, label


class NotesTests(unittest.TestCase):
    def test_graph(self):
        graph = comparison([(0, "Participation rose from 12.5% to 25%.")], "video")
        self.assertIn("bar [12.5, 25]", graph)
        self.assertIn("| V2 |", graph)
        self.assertIn("bar [1000, 500]", comparison([(0, "It cost $1,000 versus $500.")], "video"))
        self.assertIn("flowchart LR", comparison([(1, "Fast versus slow.")], "video"))

    def test_diagram(self):
        self.assertIn('P0["Step 1: Capital (CET1)"]', flow(["Step 1: Capital (CET1)", "end"]))
        self.assertLessEqual(len(label("a b c d e f g h").split()), 6)
        self.assertNotIn("]", label('x"] --> H'))

    def test_unavailable(self):
        self.assertEqual(decode("null", "Test"), {})
        self.assertEqual(decode(json.dumps(json.dumps({"idea":"It cost $47."})), "It cost $2."), {})
        result = compose("Test", "video", [(0, "A single short note.")], [])
        self.assertIn("[Unverified]", result)
        self.assertIn("```mermaid\nflowchart TD", result)
        self.assertIn("[Inference]", result)

    def test_structure(self):
        parts = [(i*60, f"Topic {i} is an important scientific concept.") for i in range(7)]
        result = compose("Test", "video", parts, [
            dict(term=f"Topic {i}", definition=s, idea=s, step=s) for i, (_, s) in enumerate(parts)])
        self.assertEqual(result.split("## Executive Summary")[1].split("## Core Concepts")[0].count("\n- "), 5)
        self.assertIn("mindmap", result)
        self.assertIn("06:00", result)
