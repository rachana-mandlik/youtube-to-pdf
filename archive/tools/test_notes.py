import json
from pathlib import Path
from chapters import VideoCaptions, chapter_marks
from notes import lesson_sections, reconcile_names
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from notes import summary, generate
from notes import compose, comparison, decode, flow, label


class NotesTests(unittest.TestCase):
    def test_no_sampling(self):
        captions = [SimpleNamespace(start=i*180, text=f"Chapter {i} explains the next step.") for i in range(51)]
        with patch("notes.generate", return_value=[]) as model:
            source = summary("Full lesson", "video", captions)
        self.assertEqual(len(model.call_args.args[0]), 51)
        for i in range(51):
            self.assertIn(f"### {i+1}. Chapter {i} ", source)

    def test_failed_section_does_not_skip_later_chapters(self):
        response = SimpleNamespace(stdout=json.dumps(json.dumps({"term":"Conclusion"})))
        with patch("notes.TEACHER", Path(".tmp/absent")), patch("notes.MODEL") as model, patch("notes.subprocess.run", side_effect=[OSError(),OSError(),OSError(),response]):
            model.is_file.return_value = True
            results = generate([(i,"Details") for i in range(4)])
        self.assertEqual(results, [{}, {}, {}, {"term":"Conclusion"}])

    def test_creator_titles_and_boundaries(self):
        marks = chapter_marks(json.dumps({"shortDescription": "00:00 Intro\n01:10 Phase 1: Capture (Wispr)\n02:25 Phase 2: Review"}))
        caps = VideoCaptions([SimpleNamespace(start=t,text=str(t)) for t in (2,69,70,145)], marks)
        parts, titles = lesson_sections(caps)
        self.assertEqual(parts, [(0, "2 69"), (70, "70"), (145, "145")])
        self.assertEqual(titles[1], "Phase 1: Capture (Wispr)")
        self.assertEqual(reconcile_names([{"idea":"Use Whisper"}],titles)[0]["idea"], "Use Wispr")

    def test_graph(self):
        graph = comparison([(0, "Participation rose from 12.5% to 25%.")], "video")
        self.assertIn("bar [12.5, 25]", graph)
        self.assertIn("| 12.5 | 25 |", graph)
        self.assertIn("bar [1000, 500]", comparison([(0, "The cost fell from $1,000 to $500.")], "video"))
        for sentence in ("784 neurons and 10 neurons.", "It ranges from 0 to 1.", "It grew from 10 days to 20 years.", "It might have jumped from 10% to 30%."):
            self.assertFalse(comparison([(0, sentence)], "video"))
        self.assertFalse(comparison([(1, "Fast versus slow.")], "video"))

    def test_sentence_filter(self):
        passage = "Each connection has its own weight. The network has weights and biases."
        result = decode(json.dumps(json.dumps({"step": "Each connection has its own weight. Each connection has a weight and a bias. There are 200 layers."})), passage)
        self.assertEqual(result["step"], "Each connection has its own weight.")

    def test_example_must_come_from_captions(self):
        passage = "A bank holds reserves to cover unexpected losses."
        generated = dict(term="Bank reserves", example="A new invention generates endless rain.")
        note = compose("Test", "video", [(0, passage)], [generated])
        self.assertNotIn("endless rain", note)

    def test_diagram(self):
        self.assertIn('P0["Step 1: Capital (CET1)"]', flow(["Step 1: Capital (CET1)", "end"]))
        self.assertLessEqual(len(label("a b c d e f g h").split()), 7)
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
        self.assertNotIn("mindmap", result)
        self.assertNotIn("xychart-beta", result)
        self.assertLess(result.index('00:00 Topic 0'), result.index('06:00 Topic 6'))
        self.assertIn("How it works", compose("Test", "video", parts[:1], [dict(term="Motion", step="A detailed explanation of motion.")]))
        self.assertIn("06:00", result)
