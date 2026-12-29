import json
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .rides import reply
from .speech import transcribe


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


def run(token, key=""):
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
                answer = handle(token, key, sessions, chat["id"], message)
                call(token, "sendMessage", chat_id=chat["id"], text=answer)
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
