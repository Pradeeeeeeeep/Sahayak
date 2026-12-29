import io
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

from sahayak.telegram import handle


@patch.dict(os.environ, {"UBER_SERVER_TOKEN": "sample"})
@patch("sahayak.fares.urlopen")
class FareTests(unittest.TestCase):
    def setUp(self):
        self.sessions = {}
        self.send(text="/ride")
        self.send(location={"latitude": 22.62, "longitude": 88.41})

    def send(self, **message):
        return handle("", "", self.sessions, 1, message)

    def test_quote(self, api):
        self.send(location={"latitude": 22.65, "longitude": 88.39})
        api.assert_not_called()
        api.return_value = io.BytesIO(b'{"prices":[{"display_name":"Auto","estimate":"INR 50-70"}]}')
        self.assertIn("Auto: INR 50-70", self.send(text="/fare"))
        request = api.call_args.args[0]
        self.assertEqual(request.get_header("Authorization"), "Token sample")
        self.assertEqual(parse_qs(urlsplit(request.full_url).query), {
            "start_latitude": ["22.62"], "start_longitude": ["88.41"],
            "end_latitude": ["22.65"], "end_longitude": ["88.39"]})
        self.assertIn("cancelled", self.send(text="no"))

    def test_missing_pin(self, api):
        self.send(text="Belgoria")
        self.assertIn("two location pins", self.send(text="/fare"))
        api.assert_not_called()

    def test_access(self, api):
        self.send(location={"latitude": 22.65, "longitude": 88.39})
        api.side_effect = HTTPError("", 403, "", {}, None)
        self.assertIn("denied", self.send(text="/fare"))
        api.assert_called_once()


@patch.dict(os.environ, {"UBER_SERVER_TOKEN": ""})
@patch("sahayak.fares._next_request", 0)
@patch("sahayak.fares.urlopen")
class MeterTests(unittest.TestCase):
    def test_meter(self, api):
        from sahayak.fares import meter_price
        self.assertEqual([meter_price(n) for n in (500, 2000, 2001, 2200, 2201)], [30,30,33,33,36])
        sessions = {}
        def send(**message):
            return handle("", "", sessions, 1, message)
        send(text="/ride")
        send(location={"latitude": 22.62, "longitude": 88.41})
        self.assertIn("OSRM", send(location={"latitude": 22.65, "longitude": 88.39}))
        api.assert_not_called()
        api.return_value = io.BytesIO(b'{"code":"Ok","routes":[{"distance":5400}]}')
        answer = send(text="/fare")
        self.assertIn("₹81", answer)
        self.assertIn("5.40 km", answer)
        self.assertIn("88.41,22.62;88.39,22.65", api.call_args.args[0].full_url)
        self.assertIn("cancelled", send(text="no"))

    def test_unavailable(self, api):
        from sahayak.fares import meter_estimate
        self.assertIn("limited", meter_estimate((0,0),(1,1)))
        api.assert_not_called()
        api.side_effect = TimeoutError()
        self.assertIn("retry", meter_estimate((22.62,88.41),(22.65,88.39)))
