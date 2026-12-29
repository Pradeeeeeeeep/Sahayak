"""Private per-chat saved pins and Telegram reply keyboards."""
import sqlite3
from pathlib import Path

MENU = "⭐ Saved places"
ADD = "➕ Custom name"
DELETE = "🗑 Delete place"
BACK = "↩ Back"
PRESETS = {"🏠 Home": "Home", "👥 Friend": "Friend", "💼 Work": "Work"}
SHARE = {"text": "📍 Share current location", "request_location": True}


def buttons(rows):
    return {"keyboard": rows, "resize_keyboard": True}


def pairs(items):
    return [items[i:i+2] for i in range(0, len(items), 2)]


class Places:
    def __init__(self, folder=None):
        folder = folder or Path(__file__).resolve().parents[1] / ".sahayak"
        folder.mkdir(mode=0o700, exist_ok=True)
        self.db = sqlite3.connect(folder / "places.sqlite3")
        self.db.execute("""CREATE TABLE IF NOT EXISTS places (
            chat INTEGER, name TEXT, lat REAL, lon REAL, PRIMARY KEY(chat, name))""")
        self.pending = {}

    def saved(self, chat):
        return {"⭐ " + name: (lat, lon) for name, lat, lon in self.db.execute(
            "SELECT name, lat, lon FROM places WHERE chat=? ORDER BY name", (chat,))}

    def keyboard(self, chat, ride, default):
        state, _ = self.pending.get(chat, ("", ""))
        if state == "menu":
            rows = pairs(list(PRESETS) + [ADD])
            if self.saved(chat):
                rows.append([DELETE])
            return buttons(rows + [[BACK]])
        if state == "delete":
            return buttons(pairs(list(self.saved(chat))) + [[BACK]])
        if state == "pin":
            return buttons([[SHARE], [BACK]])
        if state:
            return buttons([[BACK]])
        if ride and ride.destination:
            return default
        rows = [[SHARE]] if ride and not ride.pickup else []
        if not ride:
            rows.append(["/ride"])
        return buttons(rows + pairs(list(self.saved(chat))) + [[MENU]])

    def process(self, chat, message, sessions):
        text = message.get("text", "").strip()
        state, name = self.pending.get(chat, ("", ""))
        if text.lower() in ("/start", "/cancel", "/ride"):
            self.pending.pop(chat, None)
            return None
        if text == BACK:
            self.pending.pop(chat, None)
            return "Continue your ride." if chat in sessions else "Tap /ride or choose a saved pickup."
        if text in (MENU, "/places"):
            self.pending[chat] = ("menu", "")
            return "Choose a name to save or update a pin on this bot’s server."
        if state == "menu":
            if text == ADD:
                self.pending[chat] = ("name", "")
                return "Type a place name, for example Grandma or College."
            if text == DELETE:
                self.pending[chat] = ("delete", "")
                return "Tap a saved place to delete it."
            if text not in PRESETS:
                return "Choose a button or tap Back."
            name = PRESETS[text]
        elif state == "name":
            if not 1 <= len(text) <= 32 or text.startswith("/") or not any(c.isalnum() for c in text):
                return "Type a name with 1–32 characters including a letter or number."
            name = text
        elif state == "pin":
            loc = message.get("location") or message.get("venue", {}).get("location")
            if not loc:
                return "Send a location pin or tap Back."
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO places VALUES (?,?,?,?)",
                                (chat, name, loc["latitude"], loc["longitude"]))
            self.pending.pop(chat)
            return f"Saved {name}. Tap ⭐ {name} to use it."
        elif state == "delete":
            if text not in self.saved(chat):
                return "Choose a saved place to delete."
            with self.db:
                self.db.execute("DELETE FROM places WHERE chat=? AND name=?", (chat, text[2:]))
            self.pending.pop(chat)
            return f"Deleted {text[2:]}."
        elif text.startswith("⭐ "):
            pin = self.saved(chat).get(text)
            if not pin:
                return "Place unavailable. Use /places to save it."
            from .rides import Ride
            ride = sessions.setdefault(chat, Ride())
            if ride.destination:
                return "Finish this ride or use /ride to start over."
            message["location"] = dict(latitude=pin[0], longitude=pin[1])
            return None
        else:
            return None
        saved = self.saved(chat)
        name = next((label[2:] for label in saved if label[2:].casefold() == name.casefold()), name)
        if name == MENU[2:] or ("⭐ " + name not in saved and len(saved) >= 20):
            return "Choose another name or delete a place first (20 maximum)."
        self.pending[chat] = ("pin", name)
        action = "replace the existing pin for" if "⭐ " + name in saved else "save"
        return f"Send a location to {action} {name}. Use Attach → Location or share your current location."
