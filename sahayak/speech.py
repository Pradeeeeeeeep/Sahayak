"""Send voice bytes directly to Groq without exposing Telegram download URLs."""
import json
from urllib.request import Request, urlopen
from uuid import uuid4


def transcribe(key, audio):
    boundary = uuid4().hex
    header = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\n'
        f'whisper-large-v3-turbo\r\n--{boundary}\r\n'
        'Content-Disposition: form-data; name="file"; filename="voice.ogg"\r\n'
        'Content-Type: audio/ogg\r\n\r\n'
    )
    request = Request(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        data=header.encode() + audio + f"\r\n--{boundary}--\r\n".encode(),
        headers={"Authorization": f"Bearer {key}",
                 "Content-Type": f"multipart/form-data; boundary={boundary}",
                 "User-Agent": "SahayakBot/1.0"},
    )
    with urlopen(request, timeout=25) as response:
        return json.load(response)["text"].strip()
