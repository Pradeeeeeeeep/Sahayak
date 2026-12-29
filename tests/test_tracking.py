import unittest
from unittest.mock import patch
from sahayak.tracking import simulate, paths, position


class TrackingTests(unittest.TestCase):
    start = (22.62, 88.41)
    end = (22.65, 88.39)

    def setUp(self):
        self.now = 0
        self.calls = []
        self.cutoff = 999

    def wait(self, seconds):
        self.now += seconds
        return self.is_set()

    def is_set(self):
        return self.now >= self.cutoff

    def send(self, method, **params):
        self.calls.append((method, params))
        return {"message_id": len(self.calls)}

    @patch("sahayak.tracking.route_data", side_effect=TimeoutError)
    def test_full_demo(self, route):
        simulate(self.send, self, self.start, self.end, lambda: self.now)
        edits = [p for m,p in self.calls if m == "editMessageLiveLocation"]
        self.assertEqual(len(edits), 30)
        self.assertEqual({p["message_id"] for p in edits}, {2})
        for index, point in [(11, self.start), (-1, self.end)]:
            self.assertEqual((edits[index]["latitude"], edits[index]["longitude"]), point)
        self.assertIn("Straight-line", str(self.calls))
        self.assertIn("nearby", str(self.calls))
        self.assertIn("Simulation complete", str(self.calls))
        self.assertEqual(self.calls[-1][0], "stopMessageLiveLocation")

    @patch("sahayak.tracking.route_data", side_effect=TimeoutError)
    def test_stop(self, route):
        self.cutoff = 15
        simulate(self.send, self, self.start, self.end, lambda: self.now)
        self.assertEqual(self.calls[-1][0], "stopMessageLiveLocation")
        self.assertNotIn("arrived", str(self.calls))

    @patch("sahayak.tracking.route_data")
    def test_geometry(self, route):
        def leg(coords):
            return {"steps": [{"geometry": {"coordinates": coords}}]}
        route.return_value = {"routes": [{"legs": [
            leg([[1,0],[2,0],[2,1]]), leg([[2,1],[3,1]])]}]}
        approach, trip, source = paths(self.start, self.end)
        self.assertIn("OSRM", source)
        self.assertEqual(position(approach, .5), (0,2))
        self.assertEqual(position(trip, 1), (1,3))
