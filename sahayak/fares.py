"""Distance estimates for Kolkata or approved Uber fare requests."""
import threading
import math
import time
import json
import os
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def estimate(ride):
    if not ride or not ride.start or not ride.end:
        return "Start /ride and send two location pins to check fares."
    token = os.getenv("UBER_SERVER_TOKEN")
    if not token:
        return meter_estimate(ride.start, ride.end)
    query = urlencode(dict(start_latitude=ride.start[0], start_longitude=ride.start[1],
                           end_latitude=ride.end[0], end_longitude=ride.end[1]))
    request = Request("https://api.uber.com/v1.2/estimates/price?" + query,
                      headers={"Authorization": f"Token {token}"})
    try:
        with urlopen(request, timeout=8) as response:
            prices = json.load(response)["prices"]
        lines = [f"{item['display_name']}: {item['estimate']}" for item in prices
                 if item.get("estimate") and item.get("display_name")]
    except HTTPError as exc:
        exc.close()
        if exc.code in (401, 403):
            return "Uber denied fare access. Check the server token and API approval."
        return "Uber fares unavailable. Try /fare later."
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return "Could not retrieve Uber fares. Try /fare later."
    if not lines:
        return "Uber returned no estimates for these pins."
    return "Uber estimates (final fare may change)\n" + "\n".join(lines)


def meter_price(meters):
    return 30 + 3 * math.ceil(max(0, meters - 2000) / 200)


_next_request = 0.0


def meter_estimate(start, end):
    if not all(22.3 <= lat <= 22.9 and 88.1 <= lon <= 88.65 for lat, lon in (start, end)):
        return "Distance estimates are limited to the Kolkata area. Restart with /ride."
    try:
        data = route_data([start, end], "overview=false")
        if data["code"] != "Ok":
            return "No driving route found. Try /ride with pins closer to roads."
        meters = float(data["routes"][0]["distance"])
        if not math.isfinite(meters) or meters <= 0:
            raise ValueError
    except HTTPError as exc:
        exc.close()
        if exc.code == 400:
            return "Route unavailable. Try /ride with pins closer to roads."
        return "Routing unavailable. Try /fare later."
    except (OSError, ValueError, KeyError, TypeError, IndexError, RuntimeError):
        return "Could not get road distance. Please retry /fare."
    return (f"Kolkata taxi estimate: ₹{meter_price(meters)}\n"
            f"Driving distance: {meters / 1000:.2f} km\n"
            "2018 ordinary meter rates only. No live quote. Excludes waiting, tolls and extras.\n"
            "Route: OSRM · © OpenStreetMap contributors (openstreetmap.org/copyright)")

_route_lock = threading.Lock()


def route_data(pins, options):
    global _next_request
    with _route_lock:
        delay = _next_request - time.monotonic()
        if delay > 0:
            time.sleep(delay)
        _next_request = time.monotonic() + 1.1
    points = ";".join(f"{lon},{lat}" for lat, lon in pins)
    radiuses = ";".join(["250"] * len(pins))
    request = Request(
        f"https://router.project-osrm.org/route/v1/driving/{points}?{options}&radiuses={radiuses}",
        headers={"User-Agent": "SahayakBot/1.0 (Kolkata taxi prototype)"})
    with urlopen(request, timeout=8) as response:
        return json.load(response)
