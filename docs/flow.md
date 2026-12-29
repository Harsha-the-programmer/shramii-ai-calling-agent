# Flow diagram

One run of the graph is one customer call. The names match the code in `app/graph.py`.

```mermaid
flowchart TD
    START([Start: one booked visit]) --> CALL[calling_agent<br/>checks do-not-call flag, plays menu,<br/>saves every response]

    CALL -->|1 confirm or 3 reschedule| DETAIL[detail_agent<br/>word rules first, then AI model:<br/>free text to JSON, agrees a slot]
    CALL -->|2 cancel, no answer, wrong key twice,<br/>danger, do not call| DECIDE

    DETAIL -->|customer asked a question| FAQ[answer_question<br/>RAG on the FAQ and price list]
    DETAIL -->|no question, danger, do not call,<br/>or model failed| DECIDE
    FAQ -->|answered or not in FAQ| DECIDE

    DECIDE{{decision_agent<br/>plain Python rules, one-line reason}}
    DECIDE -->|clear case| DONE([End])
    DECIDE -->|needs a human| HUMAN[human_handoff<br/>saves case in human queue]
    HUMAN --> DONE

    DONE -.->|after all 10 calls| FILL[fill_from_waiting_list<br/>only freed slots, never held slots]
    FILL --> SCHEDULE[(Tomorrow's schedule)]
```

## What sends a case to a human

| Situation | What happens to the slot |
|---|---|
| Danger words such as burning, smoke or gas (urgent) | Held |
| "Do not call me again" (the human must not phone) | Held |
| No answer twice | Held |
| Wrong key twice | Held |
| Time still unclear after one question, or no slot chosen | Held. If the customer said they will not be home, it was already freed |
| AI model failed | Held |
| Question not in the FAQ | Visit stays confirmed. Only the question goes to a human |
