import tempfile
import unittest
from pathlib import Path
from sahayak.places import Places, MENU, ADD, DELETE
from sahayak.telegram import handle, keyboard


class PlaceTests(unittest.TestCase):
    def test_saved_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            places = Places(Path(folder))
            sessions = {}
            def send(text="", **msg):
                msg["text"] = text
                return places.process(1, msg, sessions) or handle("", "", sessions, 1, msg)
            try:
                send(MENU)
                send("🏠 Home")
                send(location={"latitude":22.6,"longitude":88.4})
                send("/places")
                send(ADD)
                send("College")
                send(location={"latitude":22.7,"longitude":88.5})
                places.db.close()
                places = Places(Path(folder))
                self.assertFalse(places.saved(2))
                self.assertIn("destination", send("⭐ Home"))
                send("⭐ College")
                ride = sessions[1]
                self.assertEqual(ride.start, (22.6,88.4))
                self.assertEqual(ride.end, (22.7,88.5))
                self.assertIn(["/fare","/track"], places.keyboard(1,ride,keyboard(ride))["keyboard"])
                send("/cancel")
                send(MENU)
                send(DELETE)
                send("⭐ College")
                self.assertEqual(list(places.saved(1)), ["⭐ Home"])
                send(MENU)
                send("🏠 Home")
                send("/cancel")
                self.assertEqual(places.saved(1)["⭐ Home"], (22.6,88.4))
            finally:
                places.db.close()
