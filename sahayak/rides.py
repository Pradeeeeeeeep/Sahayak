import re
from dataclasses import dataclass


@dataclass
class Ride:
    pickup: str = ""
    destination: str = ""
    start: tuple[float, float] | None = None
    end: tuple[float, float] | None = None


RIDE_REQUEST = re.compile(
    r"(?:(?:i (?:want|need|would like) to|i'd like to|can you|please) )?"
    r"(?:book|get|call)(?: me)? (?:a |an )?(?:ride|cab|taxi|uber)"
    r"(?: from (?:my |the )?(?:current location|here))?(?: please)?[.!?]*"
)

WELCOME = "Welcome to Sahayak! Type /ride to try a demo ride. Type /cancel to stop."


def reply(sessions, chat_id, message, pin=None):
    text = (message or "").strip()
    command = text.casefold()
    if command in ("/start", "/cancel"):
        sessions.pop(chat_id, None)
        return WELCOME if command == "/start" else "Demo stopped. No ride was booked."
    if command == "/ride" or RIDE_REQUEST.fullmatch(command):
        sessions[chat_id] = Ride()
        return "Where should we pick you up? Share your current location, send a pickup pin, or type an address."
    route = re.fullmatch(
        r"(?:.*?\b)?from\s+(.+?)\s+to\s+(.+?)[.!?]*", text, re.I
    ) if len(text) <= 200 else None
    if route:
        pickup, destination = (part.strip(" ,") for part in route.groups())
        if not pickup or not destination or pickup.casefold() == destination.casefold():
            return "Please give two different places, from pickup to destination."
        sessions[chat_id] = Ride(pickup)
        text = destination
        command = text.casefold()
    ride = sessions.get(chat_id)
    if command == "/help" or ride is None:
        return WELCOME
    if not text or text.startswith("/") or len(text) > 200:
        return "Please type a short text reply (up to 200 characters), or /cancel."
    if command.rstrip(".!?") in {"here", "current location", "my current location", "my location"}:
        return "Please send a location pin so I can get the coordinates."
    if not ride.pickup:
        ride.start = pin
        ride.pickup = text
        return "Where would you like to go? Send a destination pin using Attach → Location, or tell me the address."
    if not ride.destination:
        if command == ride.pickup.casefold():
            return "Please enter a different destination."
        ride.end = pin
        ride.destination = text
        return (f"Demo ride\nFrom: {ride.pickup}\nTo: {text}\n"
                "Type Yes to confirm the demo or No to cancel. No driver will be sent.")
    if command not in ("yes", "no"):
        return "Please type Yes or No."
    sessions.pop(chat_id)
    status = "Demo confirmed." if command == "yes" else "Demo cancelled."
    return status + " No ride was booked. Type /ride to start again."
