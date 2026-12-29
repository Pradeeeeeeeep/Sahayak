# SahayakBot

A Python 3.10+ Telegram ride assistant demo. Uses only the standard library.
It never contacts a ride provider or collects payment.

For automatic login, fill in the private `.env` file beside this README.
Use one line per key. Keep this file out of Git.

```dotenv
TELEGRAM_BOT_TOKEN=
GROQ_API_KEY=
```

Restart after editing. Shell environment variables take precedence.
Missing or blank credentials trigger a hidden prompt.

Run these commands from the project folder.

- Offline chat — `python3 -m sahayak --demo`
- Tests — `python3 -m unittest -v`
- Telegram — Create a bot with /newbot in Telegram's @BotFather. Run
  `python3 -m sahayak` and, if prompted, paste the token into the hidden terminal prompt.
  For unattended use, supply TELEGRAM_BOT_TOKEN through the environment.
  Keep the token private. Run one polling process with no webhook configured.

Open a private chat with your bot. Send /start, then /ride, then a pickup
and destination as separate text messages. Answer Yes or No. Use /cancel
to clear the current ride. Press Ctrl+C in the terminal to stop.

## Project layout

- sahayak/__main__.py handles startup and offline chat.
- sahayak/telegram.py polls Telegram and sends replies.
- sahayak/rides.py manages ride conversations.
- tests/test_bot.py checks conversations and mocked Telegram updates.

Use sample locations for testing. Telegram receives messages in live mode.
The bot stores unfinished rides in memory until completion, cancellation,
reset or shutdown. Replies can be lost on network errors. Voice input,
real bookings and cloud deployment are outside this demo.

## Groq voice recognition

Create a key at https://console.groq.com/keys on a free account.
Restart with `python3 -m sahayak`. If prompted, enter the Telegram token, then the
Groq key at the hidden prompt (or provide GROQ_API_KEY in the environment).
Press Enter instead of supplying a key to keep text-only mode.

Voice notes in private chats go to Groq Whisper Large V3 Turbo when enabled.
Tell testers before use. Any private user can consume the account quota.
Audio is handled in memory. Transcripts appear in Telegram replies.
Use short Telegram voice recordings (up to 60 seconds and 5 MB).
Say “Book a cab from Dum Dum to Belgoria” or use /ride and speak each
location separately. Check the names before answering Yes or No.
The route parser uses English “from … to …” phrasing. Use /cancel to reset.
# Sahayak
