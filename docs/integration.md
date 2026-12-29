# Integration design: plugging into an existing booking platform

The booking platform stays the owner of bookings. Our service makes the calls and sends back results.

```mermaid
flowchart LR
    BP[Booking platform] -->|webhook: visit events| API[Our API]
    API --> Q[(Job queue)]
    Q --> W[Worker: LangGraph agents]
    W <-->|call and key presses| TEL[Telephony provider]
    W --> AI[Groq model]
    W <--> PG[(PostgreSQL)]
    W --> MG[(MongoDB)]
    W -->|update visit, with idempotency key| BP
    W --> H[Human review screen]
```

**APIs**

| Method and path | Owner | Purpose |
|---|---|---|
| `GET /visits?date=` | Platform | Read tomorrow's visits |
| `PATCH /visits/{id}` | Platform | Send back status, slot and reason |
| `POST /call-batches` | Ours | Start confirmation calls for a date |
| `GET /schedule?date=` | Ours | Schedule by technician |
| `GET /human-cases`, `POST /human-cases/{id}/resolve` | Ours | Human review queue |

**Webhooks we receive**

| Event | What we do |
|---|---|
| `visit.created`, `visit.updated` | Save the change and queue a call if it is for tomorrow |
| `visit.cancelled` | Free the slot, stop pending calls, check the waiting list |
| `call.key_pressed`, `call.completed` (telephony) | Save the response and continue the graph |

Every webhook must carry a timestamp and an HMAC-SHA256 signature of the body. We reject a wrong signature or a timestamp older than 5 minutes, reply `200` quickly, and do the work from the queue.

**Tables:** `customers`, `visits`, `technicians`, `slots`, `schedule`, `waiting_list`, `call_responses`, plus two new ones: `webhook_events` (unique `event_id`) and `outbox` (updates still to be sent to the platform).

**Failure handling**

| Failure | Response |
|---|---|
| Temporary API error | Retry 3 times with growing waits (1, 5, 25 minutes), then send to a human |
| Duplicate webhook | `event_id` is unique, so the second copy is ignored. Our own updates carry an idempotency key |
| Groq down | Menu and safety rules still work. Free-text cases go to a human |
| Telephony down | Keep calls in the queue and retry. Alert staff if calls are not done by 7 pm |
| PostgreSQL down | Stop calling, because the do-not-call flag cannot be checked. Return `503` so the platform resends |
| MongoDB down | Keep the log in the job queue and save it later. Bookings are not affected |
| Two bookings for one slot | The unique index rejects the second. Offer the customer another slot |
