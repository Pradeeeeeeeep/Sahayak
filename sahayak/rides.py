import re
from dataclasses import dataclass


@dataclass
class Ride:
    pickup: str = ""
    destination: str = ""


WELCOME = "Welcome to Sahayak! Type /ride to try a demo ride. Type /cancel to stop."


def reply(sessions, chat_id, message):
    text = (message or "").strip()
    command = text.casefold()
    if command in ("/start", "/cancel"):
        sessions.pop(chat_id, None)
        return WELCOME if command == "/start" else "Demo stopped. No ride was booked."
    if command == "/ride":
        sessions[chat_id] = Ride()
        return "Where should the driver pick you up? Please type a place."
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
    if not ride.pickup:
        ride.pickup = text
        return "Where would you like to go?"
    if not ride.destination:
        if command == ride.pickup.casefold():
            return "Please enter a different destination."
        ride.destination = text
        return (f"Demo ride\nFrom: {ride.pickup}\nTo: {text}\n"
                "Type Yes to confirm the demo or No to cancel. No driver will be sent.")
    if command not in ("yes", "no"):
        return "Please type Yes or No."
    sessions.pop(chat_id)
    status = "Demo confirmed." if command == "yes" else "Demo cancelled."
    return status + " No ride was booked. Type /ride to start again."
