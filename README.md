# Voice AI Agent: repair visit confirmation

A small AI agent system for a home appliance repair service. It "calls" the 10 customers booked for tomorrow, confirms each visit, collects details in English, Hindi or Hindi in English letters, and builds the technician schedule. Unclear or urgent cases go to a human.

The calls are a **text simulation** in the terminal. All names and phone numbers are invented.

| Agent | Job | Uses the AI model? |
|---|---|---|
| Calling agent | Plays the menu, saves every response | No |
| Detail agent | Turns free text into checked JSON, agrees a slot | Yes |
| Decision agent | Decides each visit, fills freed slots, gives a reason | No, plain rules |

More: [flow diagram](docs/flow.md) · [integration design](docs/integration.md) · [results of the 8 test cases](results/test_cases.md)

## Setup

You need Git, Docker with Compose, and Python 3.13. You also need free API keys from [Groq](https://console.groq.com) and [LangSmith](https://smith.langchain.com). Run the commands in the project folder.

```bash
python3.13 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # then open .env and add your two keys
docker compose up -d --wait          # starts PostgreSQL (port 5433) and MongoDB (port 27017)
python main.py reset                 # creates tables and mock data
```

The first question to the FAQ downloads a 240 MB language model into `models/`. This happens once.
In `.env`, set `LANGSMITH_ENDPOINT` to the region of your LangSmith account, or tracing fails with "403 Forbidden".

## Run

| Command | What it does |
|---|---|
| `python main.py demo` | Resets, calls all 10 customers, fills freed slots, shows the schedule |
| `python main.py call --visit 1` | You play the customer and type the replies |
| `python main.py schedule` | Tomorrow's schedule by technician |
| `python main.py human-cases` | Cases sent to a human |
| `python main.py document --visit 4` | One saved MongoDB document |
| `python main.py fail-demo` | Fails on purpose, for the failed trace |
| `python main.py reset` | Restores the original mock data |
| `python -m scripts.run_test_cases` | Runs the 8 test cases with the real model |
| `python -m scripts.validate_jsonl` | Checks the 10 fine-tuning samples |
| `python -m scripts.check_threshold` | Shows FAQ similarity scores |
| `python -m pytest` | Unit tests. They use a fake model and separate test databases |

"Tomorrow" is fixed when the data is reset, so run `reset` again on a new day.

## Databases

**PostgreSQL** holds customers, visits, technicians, slots, the waiting list, call responses and the schedule. These records are connected and must always be correct. Tables, foreign keys, transactions and unique rules protect them.

**MongoDB** holds call transcripts, extracted JSON, decision logs and the human queue. Every conversation has a different length and shape, and we mostly save it once and read it whole. A flexible document fits this better than many tables.

- Table schema: [`db/schema.sql`](db/schema.sql)
- Tomorrow's schedule by technician: [`db/tomorrow_schedule.sql`](db/tomorrow_schedule.sql)
- Cases sent to a human: [`db/human_cases.js`](db/human_cases.js)
- Example saved document: [`results/example_document.json`](results/example_document.json)

```bash
docker compose exec -T postgres psql -U repair -d repair < db/tomorrow_schedule.sql
docker compose exec -T mongo mongosh --quiet repair < db/human_cases.js
```

### How double booking is prevented

The database itself refuses it. A partial unique index allows only one **active** booking for each technician, date and slot:

```sql
CREATE UNIQUE INDEX one_booking_per_technician_slot
    ON schedule (technician_id, visit_date, slot_id) WHERE active;
```

If two calls want the same place at the same moment, PostgreSQL accepts one and gives the other an error. The code catches the error and tries another technician. If all are busy, the customer keeps the old slot and a human helps. `tests/test_booking.py` proves this with two threads.

A held slot (for example, no answer) stays active, so the waiting list cannot take it. Only freed slots are filled. Places that were never booked stay empty.

## AI model, safety and FAQ

- **Model:** `openai/gpt-oss-120b` on Groq for final runs and `openai/gpt-oss-20b` for development, set by `GROQ_MODEL`. Strict JSON schema output is checked with Pydantic.
- **Limits:** at most 9 calls per minute, and 2 retries that respect `retry-after`. A normal call needs 0 to 2 model calls. A vague customer who also asks a question can need 3.
- **Safety first:** danger words and do-not-call phrases are found by simple word rules before the model runs, so they work even if Groq is down.
- **FAQ answers (RAG):** a small multilingual model on this computer finds the 3 closest entries in `data/faq.json`. Three checks stop invented answers:
  1. Similarity below **0.20**: no answer. In `scripts/check_threshold.py`, clearly unrelated questions scored 0.07 to 0.18, and 11 of 12 answerable questions scored 0.24 or more. The other one scored 0.16 and goes to a human.
  2. The model must say if the text really answers the question. A threshold alone is not enough: "How much will the repair cost?" scores 0.56 because it looks like other FAQ entries.
  3. Every number in the answer must appear in the FAQ text.

## LangSmith traces

- Successful trace: _link to be added_
- Failed trace: _link to be added_

**The failure was triggered on purpose** with `python main.py fail-demo`, which uses a model name that does not exist. The model step is marked as an error. The whole run still ends normally, because the program catches the error and sends the case to a human.

## Limitations

- Text only: no real phone calls or speech.
- Only tomorrow can be booked. A customer who wants another day goes to a human.
- The system's own messages are in English, although it understands Hindi.
- Word rules are careful and can give false alarms. For example, "AC gas refill" is treated as urgent.
- The detail agent asks for all details once. If the customer leaves something out, it is saved as unknown.
- Waiting-list customers are marked "needs confirmation". The system does not call them yet.
- MongoDB has no password and PostgreSQL has a simple one. Both accept connections only from this computer.

## Use of AI tools

I used AI coding tools (Claude Code) to help build this project.
