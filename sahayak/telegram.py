import json
import os
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .fares import estimate
from .rides import reply
from .speech import transcribe
from .tracking import Tracker
from .places import Places


def call(token, method, **fields):
    request = Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(fields).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=40) as response:
        result = json.load(response)
    if not result["ok"]:
        raise RuntimeError("Telegram rejected the request.")
    return result["result"]


MAX_BYTES = 5_000_000


def handle(token, key, sessions, chat_id, message):
    location = message.get("location") or message.get("venue", {}).get("location")
    if location:
        lat, lon = location["latitude"], location["longitude"]
        pin = f"https://maps.google.com/?q={lat},{lon}"
        answer = reply(sessions, chat_id, pin, (lat, lon))
        ride = sessions.get(chat_id)
        if ride and ride.start and ride.end:
            provider = ("Uber for an estimate" if os.getenv("UBER_SERVER_TOKEN")
                        else "OSRM for a Kolkata taxi estimate (2018 rates)")
            answer += f"\nBefore confirming, send /fare to share both pins with {provider}."
            answer += "\nTap /track to send both pins to OSRM and start a simulated ride instead. No booking."
        return answer
    if message.get("text") == "/fare":
        return estimate(sessions.get(chat_id))
    voice = message.get("voice")
    if not voice:
        answer = reply(sessions, chat_id, message.get("text"))
        if key and message.get("text") in ("/start", "/help"):
            answer += ("\nVoice notes are sent to Groq for transcription. "
                       "Try saying ‘Book a cab from Dum Dum to Belgoria’.")
        return answer
    if not key:
        return "Voice is disabled. Type /ride to use text."
    limit = "Send a voice note up to 60 seconds and 5 MB, or type your reply."
    if voice["duration"] > 60 or voice.get("file_size", 0) > MAX_BYTES:
        return limit
    try:
        path = call(token, "getFile", file_id=voice["file_id"])["file_path"]
        with urlopen(f"https://api.telegram.org/file/bot{token}/{path}", timeout=15) as response:
            audio = response.read(MAX_BYTES + 1)
        if len(audio) > MAX_BYTES:
            return limit
        text = transcribe(key, audio).rstrip(" .!?।")
    except HTTPError as error:
        error.close()
        print(f"Voice request failed (HTTP {error.code}).")
        if error.code == 429:
            return "Voice limit reached. Please type your reply or try again later."
        return "Voice service unavailable. Please type your reply."
    except (OSError, ValueError, KeyError, RuntimeError):
        return "Could not process audio. Please retry or type your reply."
    if not text or len(text) > 200:
        return "Please send a shorter, clear voice note or type your reply."
    answer = reply(sessions, chat_id, text)
    return f"I heard: {text}\n{answer}"


def keyboard(ride):
    if ride and not ride.pickup:
        return {
            "keyboard": [[{"text": "📍 Share current location", "request_location": True}]],
            "resize_keyboard": True,
            "one_time_keyboard": True,
        }
    if ride and ride.start and ride.end:
        return {"keyboard": [["/fare", "/track"], ["Yes", "No"]], "resize_keyboard": True}
    return {"remove_keyboard": True}


def run(token, key=""):
    places = Places()
    try:
        poll(token, key, places)
    finally:
        places.db.close()


def poll(token, key, places):
    tracker = Tracker(call, token)
    sessions = {}
    offset = 0
    while True:
        try:
            updates = call(token, "getUpdates", offset=offset, timeout=25,
                           allowed_updates=["message"])
            for update in updates:
                offset = update["update_id"] + 1
                message = update.get("message", {})
                chat = message.get("chat", {})
                if chat.get("type") != "private":
                    continue
                cid = chat["id"]
                command = message.get("text", "").strip().lower()
                markup = {"remove_keyboard": True}
                if cid in tracker.active:
                    event = tracker.active.get(cid)
                    if event and command in ("/cancel", "/start"):
                        event.set()
                        answer = "Demo stopped. No ride was booked. Use /ride for another."
                    else:
                        answer = "Demo in progress. Send /cancel to stop."
                elif (place_reply := places.process(cid, message, sessions)) is not None:
                    answer = place_reply
                elif command == "/track":
                    ride = sessions.get(cid)
                    if not ride or not ride.start or not ride.end:
                        answer = "Use /ride and send two location pins before /track."
                    else:
                        call(token, "sendMessage", chat_id=cid,
                             text="DEMO · Finding a simulated driver… /cancel to stop.",
                             reply_markup={"remove_keyboard": True})
                        tracker.start(cid, sessions.pop(cid))
                        continue
                else:
                    answer = handle(token, key, sessions, cid, message)
                if cid not in tracker.active:
                    ride = sessions.get(cid)
                    markup = places.keyboard(cid, ride, keyboard(ride))
                call(token, "sendMessage", chat_id=chat["id"], text=answer,
                     reply_markup=markup,
                     link_preview_options={"is_disabled": True})
        except HTTPError as error:
            error.close()
            if error.code in (401, 404, 409):
                raise SystemExit(f"Telegram HTTP {error.code}. Check the token, "
                                 "webhook settings and other running bot instances.") from None
            print(f"Telegram HTTP {error.code}. Resuming in 5 seconds.")
            time.sleep(5)
        except OSError:
            print("Connection problem. Resuming in 5 seconds.")
            time.sleep(5)
