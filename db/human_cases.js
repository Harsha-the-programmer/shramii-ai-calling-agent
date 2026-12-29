// Open cases sent to a human, urgent first.
// Run: docker compose exec -T mongo mongosh --quiet repair < db/human_cases.js
db.human_queue.find({ state: "open" }, { _id: 0 }).sort({ priority: -1, created_at: 1 })
