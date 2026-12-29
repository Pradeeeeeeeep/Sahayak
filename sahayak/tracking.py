"""Private Telegram demo rides. No dispatch or booking calls."""
import math
import threading
import time
from urllib.error import HTTPError

from .fares import route_data


def paths(start, end):
    # Invent a nearby driver, then route through pickup to destination.
    driver = (start[0] + (0.006 if start[0] < 89 else -0.006), start[1])
    try:
        data = route_data([driver, start, end], "steps=true&geometries=geojson&overview=false")
        approach, trip = data["routes"][0]["legs"]
        def points(leg):
            result = [(float(lat), float(lon)) for step in leg["steps"]
                      for lon, lat in step["geometry"]["coordinates"]]
            if len(result) < 2 or result.count(result[0]) == len(result):
                raise ValueError
            return result
        return points(approach), points(trip), "Road route · OSRM / © OpenStreetMap contributors"
    except (OSError, ValueError, KeyError, IndexError, TypeError, RuntimeError) as error:
        if isinstance(error, HTTPError):
            error.close()
        return [driver, start], [start, end], "Road routing unavailable. Straight-line animation only."


def position(points, fraction):
    scale = math.cos(math.radians(points[0][0]))
    segments = [(a, b, math.hypot(b[0]-a[0], (b[1]-a[1])*scale))
                for a, b in zip(points, points[1:])]
    remaining = sum(length for _, _, length in segments) * fraction
    for a, b, length in segments:
        if length and remaining < length:
            return tuple(x + (y-x)*remaining/length for x, y in zip(a, b))
        remaining -= length
    return points[-1]


def simulate(send, stop, start, end, clock=time.monotonic):
    def say(text):
        return send("sendMessage", text="🚕 DEMO · " + text)

    map_id = None
    try:
        approach, trip, source = paths(start, end)
        if stop.is_set():
            return
        say("Driver assigned: Asha · White sedan · DEMO 01\n" + source +
            "\nAccelerated simulation. No real car is coming. /cancel stops tracking.")
        if stop.is_set():
            return
        lat, lon = approach[0]
        map_id = send("sendLocation", latitude=lat, longitude=lon, live_period=240)["message_id"]
        for points, duration, label in [(approach, 60, "Pickup"), (trip, 90, "Destination")]:
            if stop.is_set():
                return
            status = say(f"{label} in about {duration}s")["message_id"]
            started = clock()
            previous = duration
            nearby = False
            while not stop.wait(5):
                elapsed = min(duration, clock() - started)
                lat, lon = position(points, elapsed/duration)
                try:
                    send("editMessageLiveLocation", message_id=map_id, latitude=lat, longitude=lon)
                except HTTPError as error:
                    with error:
                        if error.code != 400 or b"message is not modified" not in error.read():
                            raise
                left = math.ceil(duration - elapsed)
                if stop.is_set():
                    return
                if left != previous:
                    send("editMessageText", message_id=status,
                         text=f"🚕 DEMO · {label} in about {left}s" if left else f"🚕 DEMO · {label} reached")
                    previous = left
                if not left:
                    break
                if points is approach and left <= 15 and not nearby:
                    say("Your simulated driver is nearby.")
                    nearby = True
            if stop.is_set():
                return
            if points is approach:
                say("Your simulated driver has arrived at pickup.")
                if stop.wait(5):
                    return
                say("Trip started.")
        say("Destination reached. Simulation complete.")
    finally:
        if map_id is not None:
            send("stopMessageLiveLocation", message_id=map_id)


class Tracker:
    def __init__(self, call, token):
        self.call = call
        self.token = token
        self.active = {}

    def start(self, chat, ride):
        stop = threading.Event()
        self.active[chat] = stop

        def send(method, **fields):
            return self.call(self.token, method, chat_id=chat, **fields)

        def worker():
            try:
                simulate(send, stop, ride.start, ride.end)
            except (OSError, RuntimeError, KeyError, ValueError):
                if not stop.is_set():
                    try:
                        send("sendMessage", text="Demo tracking interrupted. Restart with /ride.")
                    except (OSError, RuntimeError):
                        pass
            finally:
                self.active.pop(chat, None)

        threading.Thread(target=worker, daemon=True).start()
