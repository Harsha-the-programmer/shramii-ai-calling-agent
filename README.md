<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&height=230&color=0:050816,35:101B3A,70:063B68,100:00D4FF&text=AI%20CALLING%20AGENT&fontColor=EAF7FF&fontSize=46&fontAlignY=38&desc=CONFIRMS%20REPAIR%20VISITS%20%E2%80%A2%20COLLECTS%20DETAILS%20%E2%80%A2%20BUILDS%20THE%20SCHEDULE&descSize=13&descAlignY=58&animation=fadeIn" width="100%" alt="AI Calling Agent: confirms repair visits, collects details, builds the schedule"/>

<img src="https://readme-typing-svg.demolab.com?font=JetBrains+Mono&weight=600&size=19&duration=2600&pause=800&color=38BDF8&center=true&vCenter=true&repeat=true&width=700&height=45&lines=3+AGENTS+CONNECTED+WITH+LANGGRAPH;UNDERSTANDS+ENGLISH%2C+HINDI+AND+HINGLISH;SAFETY+RULES+RUN+BEFORE+THE+AI;NO+DOUBLE+BOOKING.+EVER." alt="3 agents connected with LangGraph. Understands English, Hindi and Hinglish. Safety rules run before the AI. No double booking."/>

<br/>

<img src="https://img.shields.io/badge/TEST_CASES-8_%2F_8_PASS-0B1220?style=for-the-badge&labelColor=047857" alt="8 of 8 test cases pass"/>
<img src="https://img.shields.io/badge/UNIT_TESTS-51_PASS-0B1220?style=for-the-badge&labelColor=047857" alt="51 unit tests pass"/>
<img src="https://img.shields.io/badge/PYTHON-3.13-0B1220?style=for-the-badge&logo=python&logoColor=38BDF8" alt="Python 3.13"/>

<br/><br/>

**An internship assignment for Shramii: a small AI agent system for a home appliance repair service.**

[Overview](#01--overview) · [Agent flow](#02--agent_flow) · [Setup](#03--setup) · [Run it](#04--run_it) · [Test cases](#05--test_cases) · [Scripts](#06--scripts_folder) · [Tests](#07--tests_folder) · [Every file](#08--project_files) · [Databases](#09--databases) · [AI and safety](#10--ai_faq_and_safety)

</div>

---

## `01 / OVERVIEW`

A repair service has **10 visits booked for tomorrow**, **3 technicians** and **4 customers on a waiting list**. This system "calls" each customer, confirms the visit, collects the details and builds the technician schedule. Unclear or urgent cases go to a human.

<table>
<tr>
<td width="33%" valign="top">

### 📞 Calling agent

Plays the menu: *press 1 to confirm, 2 to cancel, 3 to reschedule*. Saves every response, including no answer and wrong key.

**Plain Python**

</td>
<td width="33%" valign="top">

### 📝 Detail agent

Reads free text in English, Hindi or Hinglish (Hindi in English letters). Turns it into checked JSON and agrees a free slot.

**AI model**

</td>
<td width="33%" valign="top">

### 📅 Decision agent

Decides each visit with a one-line reason. Fills freed slots from the waiting list.

**Plain Python rules**

</td>
</tr>
</table>

<img src="assets/live-call.png" width="100%" alt="The web page during a call. A customer replies in Hinglish, and the page shows the extracted JSON and the final decision."/>

<p align="center"><sub>A real run: the customer replies in Hinglish, and the page shows what each agent did.</sub></p>

> [!NOTE]
> The calls are a **text simulation**, which the assignment allows. No real phone calls are made. All names and phone numbers are invented.

## `02 / AGENT_FLOW`

One run of the LangGraph graph is one customer call. The names match the code in [`app/graph.py`](app/graph.py).

```mermaid
flowchart TD
    START([One booked visit]) --> CALL[calling_agent<br/>menu and key presses]
    CALL -->|1 confirm or 3 reschedule| DETAIL[detail_agent<br/>free text to JSON]
    CALL -->|cancel, no answer, wrong key twice,<br/>danger, do not call| DECIDE
    DETAIL -->|customer asked a question| FAQ[answer_question<br/>RAG on the FAQ]
    DETAIL -->|no question, danger, do not call,<br/>or model failed| DECIDE
    FAQ --> DECIDE{{decision_agent<br/>rules and reason}}
    DECIDE -->|clear case| DONE([End])
    DECIDE -->|needs a human| HUMAN[human_handoff<br/>human queue]
    HUMAN --> DONE
    DONE -.->|after all calls| FILL[fill_from_waiting_list]
    FILL --> SCHEDULE[(Tomorrow's schedule)]
```

**When does a human take over?** Danger, "do not call me", no answer twice, wrong key twice, a time that is still unclear, a question the FAQ cannot answer, or a failed AI model.

<img src="assets/schedule.png" width="100%" alt="Tomorrow's schedule by technician after all 10 calls, with a status and reason for each visit"/>

<p align="center"><sub>The schedule after all 10 calls. Every place has a status and a reason.</sub></p>

## `03 / SETUP`

<div align="center">
<img src="https://skillicons.dev/icons?i=python,fastapi,postgres,mongodb,docker&theme=dark" alt="Python, FastAPI, PostgreSQL, MongoDB and Docker"/>

**LangGraph · LangChain · LangSmith · Groq · fastembed · Pydantic · pytest**
</div>

**You need:** Git, Docker with Compose, Python 3.13, and free API keys from [Groq](https://console.groq.com) and [LangSmith](https://smith.langchain.com).

**1. Get the code and install it**

```bash
git clone https://github.com/Harsha-the-programmer/shramii-ai-calling-agent.git
cd shramii-ai-calling-agent
python3.13 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**2. Add your keys**

```bash
cp .env.example .env
```

Open `.env` and fill in `GROQ_API_KEY` and `LANGSMITH_API_KEY`. Set `LANGSMITH_ENDPOINT` to the region of your LangSmith account, or tracing fails with "403 Forbidden".

**3. Start the databases and load the mock data**

```bash
docker compose up -d --wait          # PostgreSQL on port 5433, MongoDB on port 27017
python main.py reset
```

The first FAQ search downloads a 240 MB language model into `models/`. This happens once.

## `04 / RUN_IT`

### The web page (easiest)

```bash
python main.py web
```

Open **http://127.0.0.1:8000**. Press **Call** next to a customer and play the customer with the buttons or by typing. Stop it with `Ctrl+C`.

| Call | Press | Then type | What happens |
|---|---|---|---|
| Rahul (4) | 3 | `Kal 4 baje aana, microwave garam nahi kar raha, SBI bank ke paas` | Moves to 4-6 |
| Karan (6) | 1 | `There is a burning smell` | Safety advice, urgent, goes to a human |
| Fatima (7) | 1 | `How much will the repair cost?` | Says it does not know, visit stays confirmed |

### The terminal

All commands use [`main.py`](main.py):

| Command | What it does |
|---|---|
| `python main.py demo` | Resets, calls all 10 customers with prepared replies, fills freed slots, shows the schedule |
| `python main.py call --visit 1` | Calls one customer. You type the replies. An empty line means no answer |
| `python main.py schedule` | Shows tomorrow's schedule by technician, and the waiting list |
| `python main.py human-cases` | Shows the cases sent to a human |
| `python main.py document --visit 4` | Shows one saved MongoDB document. Call that visit first |
| `python main.py fail-demo` | Fails on purpose, to show how a model failure is handled |
| `python main.py reset` | Restores the original mock data |

> [!TIP]
> "Tomorrow" is fixed when the data is reset, so run `reset` again on a new day. Groq's free plan allows 10 requests per minute, so a second run may wait for a moment.

## `05 / TEST_CASES`

All 8 cases pass with the real model, `openai/gpt-oss-120b`. Case 4 has two versions, so there are 9 runs. Full conversations: [`results/test_cases.md`](results/test_cases.md).

| # | Customer behaviour | What the system does |
|---|---|---|
| 1 | Presses 7 | Saves the wrong key, repeats the menu once, then sends the case to a human |
| 2 | Does not answer | Tries twice, holds the slot, sends the case to a human |
| 3 | Presses 1, then says "Actually, I will not be home" | The latest message wins: frees the slot and offers new ones |
| 4 | "Come sometime after lunch, maybe" | Asks one clear question with the free afternoon slots. Still unclear: a human |
| 5 | Asks for a full slot | Says it is full and offers the nearest free slots |
| 6 | Reports a burning smell | Gives safety advice, marks it urgent, sends it to a human |
| 7 | "How much will the repair cost?" | Says it does not know. The question goes to a human and the visit stays booked |
| 8 | "Do not call me again" | Apologises, stops, saves a flag and blocks any later call |

## `06 / SCRIPTS_FOLDER`

Three helper programs. The app does not need them to run. Start them from the project folder.

| File | Command | Purpose | Uses Groq? |
|---|---|---|---|
| [`run_test_cases.py`](scripts/run_test_cases.py) | `python -m scripts.run_test_cases` | Runs the 8 test cases with the real model, checks each one and writes `results/test_cases.md`. **It resets the demo data** | Yes, about 7 calls |
| [`validate_jsonl.py`](scripts/validate_jsonl.py) | `python -m scripts.validate_jsonl` | Checks that the 10 fine-tuning samples match the JSON format | No |
| [`check_threshold.py`](scripts/check_threshold.py) | `python -m scripts.check_threshold` | Shows how similar 20 questions are to the FAQ. Used to choose the 0.20 limit | No |

**Use `python -m scripts.name`, not `python scripts/name.py`.** The first form lets Python find the `app` folder.

## `07 / TESTS_FOLDER`

51 automatic tests. They use a **fake AI model** and **separate test databases**, so they use no Groq quota and never touch the demo data. Docker must be running.

```bash
python -m pytest                             # all tests
python -m pytest -v                          # all tests, with their names
python -m pytest tests/test_booking.py       # one file
python -m pytest -k same_time                # only the double-booking race test
```

| File | Tests | What it proves |
|---|---|---|
| [`test_rules.py`](tests/test_rules.py) | 33 | Danger words and "do not call" are found in English, Hindi and Hinglish. Each decision rule gives the right status |
| [`test_graph.py`](tests/test_graph.py) | 11 | The graph takes the right route. A failed model goes to a human. An invented price is rejected |
| [`test_booking.py`](tests/test_booking.py) | 4 | Two bookings at the same moment: only one wins. The waiting list gets only freed slots |
| [`test_web.py`](tests/test_web.py) | 3 | The web page can make a call, hang up and fill freed slots |
| [`conftest.py`](tests/conftest.py) | - | Prepares fresh test databases before every test |

**Scripts or tests?** `scripts/run_test_cases.py` shows how the system behaves with the real AI. `tests/` checks that the code is correct, quickly and without the AI.

## `08 / PROJECT_FILES`

```
├── main.py               all terminal commands
├── docker-compose.yml    PostgreSQL and MongoDB
├── requirements.txt      Python libraries with fixed versions
├── .env.example          template for your keys
├── app/                  the agents and everything they need
├── web/                  the web page
├── db/                   tables, mock data and queries
├── data/                 FAQ, prepared replies, fine-tuning samples
├── scripts/              helper programs
├── tests/                automatic tests
├── results/              saved output from real runs
├── submission/           flow diagram, integration design, test results, traces, fine-tuning samples
└── assets/               pictures for this README
```

<details>
<summary><b>app/ : what each file does</b></summary>

| File | Purpose |
|---|---|
| `graph.py` | Connects the agents with LangGraph: nodes, routing functions and human handoff |
| `calling_agent.py` | Agent 1: do-not-call check, menu, saving responses |
| `detail_agent.py` | Agent 2: free text to JSON, agreeing a slot |
| `decision_agent.py` | Agent 3: decision rules and the waiting list |
| `rag.py` | Finds FAQ entries and answers only from them |
| `safety.py` | Word rules for danger and "do not call" |
| `llm.py` | Calls Groq with a speed limit and retries. Also the fake model for tests |
| `models.py` | The data shapes: extracted JSON, decision and graph state |
| `phone.py` | The simulated phone line |
| `web.py` | The API behind the web page (FastAPI) |
| `postgres.py`, `mongo.py` | All database code |
| `config.py` | Reads the settings from `.env` |

</details>

<details>
<summary><b>db/, data/ and results/ : what each file does</b></summary>

| File | Purpose |
|---|---|
| `db/schema.sql` | Creates the PostgreSQL tables |
| `db/seed.sql` | Mock customers, technicians, bookings and waiting list |
| `db/tomorrow_schedule.sql` | Query: tomorrow's schedule by technician |
| `db/human_cases.js` | MongoDB query: cases sent to a human |
| `data/faq.json` | 12 short FAQ and price entries |
| `data/demo_calls.json` | Prepared customer replies for the demo |
| `data/finetune_samples.jsonl` | 10 sample training examples. No model was trained |
| `results/test_cases.md` | Results of the 8 test cases |
| `results/demo_output.txt` | Output of the full demo |
| `results/example_document.json` | One saved MongoDB document |

</details>

## `09 / DATABASES`

<table>
<tr>
<td width="50%" valign="top">

### 🐘 PostgreSQL

Customers, visits, technicians, slots, waiting list, call responses and the schedule.

**Why:** these records are connected and must always be correct. Foreign keys, transactions and unique rules protect them.

</td>
<td width="50%" valign="top">

### 🍃 MongoDB

Call transcripts, extracted JSON, agent decisions and the human queue.

**Why:** every conversation has a different length and shape. We save it once and read it as a whole.

</td>
</tr>
</table>

Run the two example queries (on Windows, use Git Bash):

```bash
docker compose exec -T postgres psql -U repair -d repair < db/tomorrow_schedule.sql
docker compose exec -T mongo mongosh --quiet repair < db/human_cases.js
```

### How double booking is prevented

The database itself refuses it. Only one **active** booking is allowed for each technician, date and slot:

```sql
CREATE UNIQUE INDEX one_booking_per_technician_slot
    ON schedule (technician_id, visit_date, slot_id) WHERE active;
```

If two calls want the same place at the same moment, PostgreSQL accepts one and refuses the other. The code then tries another technician. If all are busy, the customer keeps the old slot and a human helps.

A customer who did not answer keeps an active, held slot, so the waiting list cannot take it. Only freed slots are filled. Places that were never booked stay empty.

## `10 / AI_FAQ_AND_SAFETY`

**Safety first.** Simple word rules look for danger and "do not call" requests **before** the AI model runs. They work even if Groq is down.

**Model.** `openai/gpt-oss-120b` on Groq for final runs and `openai/gpt-oss-20b` for development, set by `GROQ_MODEL` in `.env`. The model must follow a strict JSON schema, and Pydantic checks the result.

**Limits.** At most 9 model calls per minute, and 2 retries that respect `retry-after`. A normal customer needs 0 to 2 model calls. A vague customer who also asks a question can need 3. If the model still fails, the case goes to a human and the program continues.

**FAQ answers (RAG).** A small multilingual model on your computer finds the 3 closest entries in `data/faq.json`. Three checks stop invented answers:

1. **Similarity.** Below 0.20 there is no answer. In 20 test questions, clearly unrelated ones scored 0.07 to 0.18, and 11 of 12 answerable ones scored 0.24 or more. The other one scored 0.16 and goes to a human.
2. **Does it really answer?** The model must say if the text answers the question. Similarity alone is not enough: "How much will the repair cost?" scores 0.56, but the FAQ has no answer.
3. **Numbers.** Every number in the answer must appear in the FAQ text.

## `11 / LANGSMITH_TRACES`

- ✅ **[Successful trace](https://aws.smith.langchain.com/public/b30fa5c4-2e11-4101-9bdc-801453620b5a/r):** a customer asks "Can I pay by UPI?" and gets an answer from the FAQ
- ❌ **[Failed trace](https://aws.smith.langchain.com/public/07671863-d5dc-43e1-b035-b599a93822ef/r):** the model call fails and the case goes to a human

**The failure was triggered on purpose** with `python main.py fail-demo`, which uses a model name that does not exist. The model step is marked as an error. The whole run still ends normally, because the program catches the error and sends the case to a human.

## `12 / LIMITATIONS`

- No real phone calls and no speech input.
- The web page has no login and handles one call at a time. It is for a demo on your own computer.
- Only tomorrow can be booked. A customer who wants another day goes to a human.
- The system's own messages are in English, although FAQ answers can be in the customer's language.
- Word rules can give false alarms. For example, "AC gas refill" is treated as urgent.
- Details are asked for once. Anything the customer leaves out is saved as unknown.
- Waiting-list customers are marked "needs confirmation". The system does not call them automatically.
- MongoDB has no password and PostgreSQL has a simple one. Both accept connections only from your own computer.

## `13 / SUBMISSION_FILES`

| What the assignment asks for | Where it is |
|---|---|
| Flow diagram | [`submission/flow-diagram.png`](submission/flow-diagram.png) |
| Integration design page | [`submission/integration.pdf`](submission/integration.pdf), and [only the diagram](submission/integration-diagram.png) |
| 10 fine-tuning samples (JSONL) | [`submission/finetune_samples.jsonl`](submission/finetune_samples.jsonl), a copy of the file in `data/`. Each line turns a customer reply in English, Hindi or Hinglish into the JSON format |
| Two LangSmith traces | [`submission/langsmith_traces.md`](submission/langsmith_traces.md) |
| Results for the 8 test cases | [`submission/test_cases.md`](submission/test_cases.md), a copy of the file in `results/`. It has the full conversation, final status, reason and PASS or FAIL for each |

---

<div align="center">

**Built by [Harsha Kamishetty](https://github.com/Harsha-the-programmer)** for the Shramii AI/ML internship assignment.

<img src="https://capsule-render.vercel.app/api?type=waving&section=footer&height=110&color=0:050816,35:101B3A,70:063B68,100:00D4FF" width="100%" alt=""/>

</div>
