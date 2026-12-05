# Sahyadri Bank: Multilingual Voice Customer Service

IIM Mumbai Capstone Project

A voice agent that handles bank customer service calls in **English and 10 Indian languages** (Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil and Telugu), all the languages Sarvam's bulbul:v3 voice speaks. A web dashboard shows, live, what the agent looks up and changes.

## The problem

Most Indian bank customers are more comfortable speaking their own language than English, but phone banking is still mostly English menus or long waits for an agent. This demo shows a voice agent that:

- answers in whichever language the caller speaks, and follows them if they switch mid-call;
- verifies the caller with the last four digits of their account number and their date of birth;
- blocks a lost or misused credit card, after the caller confirms;
- issues a replacement card and confirms, or updates, the mailing address before shipping it;
- reads out the account balance and recent transactions.

Every action is a real update to a dummy bank database. The dashboard shows the customer record filling in and an activity log of each step the agent takes.

## Tech used

| Layer | Technology |
|-------|------------|
| Real-time audio and agent framework | [LiveKit Agents](https://docs.livekit.io/agents/) (Python) on LiveKit Cloud |
| Speech to text | [Sarvam](https://www.sarvam.ai/) `saaras:v4`, which detects the language automatically |
| Text to speech | Sarvam `bulbul:v3`; the voice switches to the caller's language on every turn |
| LLM and tool calling | `openai/gpt-4.1-mini` through LiveKit Inference |
| Web dashboard | Next.js 15, React 19, Tailwind CSS, LiveKit React components |
| Bank database | CSV files (accounts, credit cards, transactions) |
| Packaging | Docker Compose |

## How it works

```
Browser (web/)  ◄──── audio + transcript ────►  LiveKit Cloud room  ◄────►  Voice agent (agent/)
      ▲                                                                       │  Sarvam STT → LLM + tools → Sarvam TTS
      └──────── "bank.events" text stream: customer record, activity ────────┘  reads/writes data/*.csv
```

1. The caller speaks into the browser, and the audio goes to the agent through a LiveKit room.
2. Sarvam transcribes the speech and reports its language. The agent then switches Sarvam's voice to that language.
3. The LLM decides what to do and calls tools such as `verify_customer`, `block_credit_card` or `get_account_balance`. The tools read and write the CSVs, and code, not the LLM, enforces that nothing happens before verification.
4. Each tool call sends JSON events to the browser on the `bank.events` text stream. The dashboard renders them as the customer record and the activity log.

## Project structure

```
.
├── agent/                      # LiveKit voice agent (Python, uv)
│   ├── src/
│   │   ├── agent.py            # pipeline (Sarvam STT/TTS, LLM), tools, language switching
│   │   ├── bank_db.py          # CSV-backed bank database
│   │   ├── ui_events.py        # live events for the dashboard
│   │   └── prompts/            # system prompt sections and greeting (Markdown)
│   ├── tests/                  # pytest: database, dashboard events, agent behaviour
│   ├── scenarios.yaml          # LiveKit simulation scenarios
│   └── Dockerfile
├── web/                        # Next.js dashboard
│   ├── components/bank/        # call panel, customer record, activity log
│   ├── hooks/useBankEvents.ts  # reads the agent's live events
│   └── Dockerfile
├── data/
│   ├── seed/                   # original demo data (committed)
│   └── *.csv                   # working copies the agent changes (git-ignored)
├── presentation/               # Slidev deck (slides.md, Mermaid diagrams)
├── scripts/reset_data.py       # restore data/ from data/seed/
└── docker-compose.yml          # runs agent + web together
```

## Quick start

With Docker Desktop running and `agent/.env.local` and `web/.env.local` filled in (see [SETUP.md](SETUP.md)):

```bash
python3 scripts/reset_data.py
docker compose up --build
```

Open <http://localhost:3000>, click **Start call** and allow microphone access.

## Documentation

- **[SETUP.md](SETUP.md):** accounts and keys, running with Docker Compose, local development without Docker, and troubleshooting.
- **[DEMO.md](DEMO.md):** the demo script, test customers, prompts to try in each language, and automated tests.
- **[PRESENT.md](PRESENT.md):** how to run and export the capstone presentation (a Slidev deck in `presentation/`).

## Roadmap

1. ~~Configure Sarvam for Indian languages~~ (done: English and 10 Indian languages, with automatic language detection).
2. ~~Banking dashboard~~ (done: live customer record and activity log).
3. ~~Fictional customer and card records~~ (done: CSV files in `data/`).
4. ~~Card block, replacement, address and balance tools~~ (done). Forms and internet-banking requests are still to do.
5. Add RBI question answering with links to official sources.
