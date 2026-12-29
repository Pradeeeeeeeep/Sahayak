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

## Pickup and destination pins

Say or type “I want to book a ride” in a private Telegram chat. Tap
**Share current location** for pickup. In the next message use Attach →
Location to choose a destination pin, or send an address by text or voice.
Check both points before confirming. A typed place name stays as text.
Pins appear as Google Maps links in the chat. Opening a link shares that
point with Google. The bot uses the initial pin only and does not track movement.

## Distance estimate in Telegram (default)

Leave UBER_SERVER_TOKEN blank. Send /ride and two pins, then tap /fare
before confirming. Both coordinates go to the public OSRM demo service
for a driving route. For light testing only. Use a dedicated router for production.
A rough Kolkata-area bounding box filters out distant routes.

The 2018 ordinary meter schedule charges ₹30 through 2 km and ₹3 per
additional 200 m. The demo rounds partial blocks up. It excludes waiting,
luggage, tolls and other extras. This historical baseline is not a live quote.
Source: https://wbxpress.com/taxi-fares-2018/
Routing: OSRM using © OpenStreetMap contributors https://www.openstreetmap.org/copyright

## Optional Uber estimates inside Telegram

Uber must approve your application for GET /v1.2/estimates/price.
See https://developer.uber.com/docs/riders/references/api/v1.2/estimates-price-get
for access requirements. Set UBER_SERVER_TOKEN in .env to the approved
server token and restart. Use a private test bot since any private chat
can use the configured account's quota.

Send /ride, pickup pin, destination pin, then tap /fare before confirming.
Only /fare sends coordinates to Uber. Tap it again for a fresh request.
Prices are provider estimates, not guaranteed charges or availability.
Yes ends the demo without booking. No external fare links or simulated
prices are used. Text addresses require new pins via /ride.

## Simulated Telegram tracking

Restart the bot, send /ride and two pins in a private chat. Optionally
check /fare. Tap /track **before Yes** to start the simulation. Yes still
ends the original text demo. The tracking command sends both pins plus a
fictional nearby driver point to the public OSRM demo router. No ride is
booked. The app uses a straight-line animation if routing fails.

The simulated pickup takes about 60 seconds, followed by a 5 second pause
and a 90 second trip. The bot updates one live map and a countdown about
every five seconds. Use /cancel to stop. Timings are simulated, not traffic
predictions. Tracking is in memory. If the process exits unexpectedly,
the live location expires automatically after its 240-second lifetime.

## Saved places

Send /places or tap ⭐ Saved places. Select Home, Friend, Work or Custom
name and send a pin. Repeat the name to update it. Tap Back to leave
without saving. Use Delete place and select a name to remove it.
Choose a saved button as pickup or destination. From idle, selecting a
saved place starts a ride with that pickup.

Up to 20 named pins per private chat persist in .sahayak/places.sqlite3
on the bot host, unencrypted and excluded from Git. Protect this directory.
Deleting a saved place does not remove old Telegram messages or active rides.
