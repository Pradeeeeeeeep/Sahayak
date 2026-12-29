import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from sahayak.telegram import handle


class VoiceTests(unittest.TestCase):
    note = {"voice": {"duration": 6, "file_id": "sample"}}

    @patch("sahayak.telegram.call", return_value={"file_path": "voice/sample.oga"})
    @patch("sahayak.telegram.urlopen")
    @patch("sahayak.speech.urlopen")
    def test_route(self, groq, telegram, api):
        telegram.return_value = io.BytesIO(b"OggS")
        groq.return_value = io.BytesIO(b'{"text":"Book a cab from Dum Dum to Belgoria."}')
        sessions = {}
        answer = handle("private-token", "key", sessions, 1, self.note)
        self.assertIn("From: Dum Dum\nTo: Belgoria", answer)
        request = groq.call_args.args[0]
        self.assertIn(b"whisper-large-v3-turbo", request.data)
        self.assertIn(b"OggS", request.data)
        self.assertNotIn(b"private-token", request.data)
        self.assertIn("confirmed", handle("", "", sessions, 1, {"text": "Yes"}))

    @patch("sahayak.telegram.call")
    def test_limits(self, api):
        self.assertIn("disabled", handle("", "", {}, 1, self.note))
        self.assertIn("60 seconds", handle("", "key", {}, 1, {"voice": {"duration": 61}}))
        api.assert_not_called()
        api.side_effect = HTTPError("", 429, "", {}, None)
        self.assertIn("limit reached", handle("", "key", {}, 1, self.note))
