import unittest
from unittest.mock import patch

from sahayak.rides import reply
from sahayak.telegram import run


class BotTests(unittest.TestCase):
    def test_confirmation_and_cancellation(self):
        for choice, expected in [("Yes", "confirmed"), ("No", "cancelled")]:
            sessions = {}
            for text in ["/ride", "Dum Dum", "Belgoria"]:
                answer = reply(sessions, 1, text)
            self.assertIn("From: Dum Dum\nTo: Belgoria", answer)
            self.assertIn("Yes or No", reply(sessions, 1, "maybe"))
            self.assertIn(expected, reply(sessions, 1, choice))
            self.assertFalse(sessions)

    def test_separate_chats_and_validation(self):
        sessions = {}
        for chat in [1, 2]:
            reply(sessions, chat, "/ride")
        reply(sessions, 1, "Dum Dum")
        reply(sessions, 2, "/cancel")
        self.assertIn("different", reply(sessions, 1, "dum dum"))
        self.assertIn("short text", reply(sessions, 1, None))
        self.assertNotIn(2, sessions)

    @patch("sahayak.telegram.call")
    def test_private_messages_only(self, api):
        api.side_effect = [[{"update_id": i, "message": {
            "chat": {"id": i, "type": kind}, "text": "/ride"}}
            for i, kind in enumerate(["group", "private"])], {}, KeyboardInterrupt]
        with self.assertRaises(KeyboardInterrupt):
            run("mock")
        self.assertEqual(api.call_count, 3)
        self.assertEqual(api.call_args_list[1].kwargs["chat_id"], 1)
        self.assertEqual(api.call_args.kwargs["offset"], 2)
