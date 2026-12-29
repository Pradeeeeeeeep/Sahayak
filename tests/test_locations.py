import io
import unittest
from unittest.mock import patch

from sahayak.telegram import handle, keyboard


class LocationTests(unittest.TestCase):
    def setUp(self):
        self.sessions = {}

    def send(self, **message):
        return handle("token", "key", self.sessions, 1, message)

    @patch("sahayak.telegram.call", return_value={"file_path": "voice.oga"})
    @patch("sahayak.telegram.urlopen", return_value=io.BytesIO(b"OggS"))
    @patch("sahayak.telegram.transcribe", return_value="I want to book a ride.")
    def test_voice_then_two_pins(self, speech, download, api):
        self.assertIn("current location", self.send(voice={"duration": 3, "file_id": "a"}))
        self.assertTrue(keyboard(self.sessions[1])["keyboard"][0][0]["request_location"])
        pickup = {"latitude": 22.62, "longitude": 88.41}
        self.assertIn("destination pin", self.send(location=pickup))
        self.assertTrue(keyboard(self.sessions[1])["remove_keyboard"])
        self.assertIn("different", self.send(location=pickup))
        summary = self.send(location={"latitude": 22.65, "longitude": 88.39})
        self.assertIn("From: https://maps.google.com/?q=22.62,88.41", summary)
        self.assertIn("To: https://maps.google.com/?q=22.65,88.39", summary)
        speech.assert_called_once()
        self.assertIn("confirmed", self.send(text="yes"))
        self.assertFalse(self.sessions)

    def test_pin_and_address(self):
        self.send(text="Book a cab from my current location")
        self.send(text="my current location")
        self.assertFalse(self.sessions[1].pickup)
        self.send(location={"latitude": 0, "longitude": -1.5})
        self.assertIn("To: Belgoria", self.send(text="Belgoria"))
        self.send(text="/cancel")
        self.assertFalse(self.sessions)
