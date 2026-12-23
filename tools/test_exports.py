"""Offline checks for the public and phone export paths."""
import unittest
from unittest.mock import patch

from app import app, video_id


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.item = dict(url="https://youtu.be/aircAruvnKk", title="A/B",
                         xml='<transcript><text start="1.5">Hello</text></transcript>')

    def test_links(self):
        self.assertEqual(video_id("youtube.com/shorts/aircAruvnKk"), "aircAruvnKk")
        self.assertIsNone(video_id("https://fake.youtube.com/watch?v=aircAruvnKk"))

    @patch("app.render", return_value=b"%PDF-1.4")
    @patch("app.fetch", side_effect=AssertionError("Phone uploads must not fetch captions"))
    def test_phone_export(self, fetch, render):
        response = self.client.post("/pdf", json=self.item)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/pdf")
        self.assertIn("A-B.pdf", response.headers["Content-Disposition"])
        self.assertEqual(render.call_args.args[2][0].text, "Hello")
        fetch.assert_not_called()

    def test_invalid_uploads(self):
        for xml in ["<bad/>", "<!DOCTYPE x><transcript/>",
                    '<transcript><text start="nan">Hello</text></transcript>']:
            with self.subTest(xml=xml):
                response = self.client.post("/pdf", json=dict(self.item, xml=xml))
                self.assertEqual(response.status_code, 400)
