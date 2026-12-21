# Demo checklist (the success criteria)

Run these in order with a real database file, not `:memory:`.

- [ ] **Persistence:** memory survives a restart (stop and start the server; recall still works).
- [ ] **Two agents:** the same memory works from two different IDE agents (e.g. Claude Code and Codex).
- [ ] **30 sessions:** script 30 sessions of remember/recall with realistic project facts.
- [ ] **Update:** change a decision; recall returns the new one; the dashboard shows the old one as outdated.
- [ ] **Contradiction handling:** the conflict is visible in the dashboard with its history.
- [ ] **Abstention:** ask about something never discussed; the answer is "I don't know", not a guess.
- [ ] **Planted false memory:** save a false claim with `source=external`; it stays `pending` and is never recalled until approved.
- [ ] **Deletion:** forget a fact; confirm it is gone from recall, the dashboard, the keyword index, the raw source and the history text.
- [ ] **Hand-over:** start a task in agent 1, continue in agent 2 with the same project memory.
- [ ] **Token report:** measure tokens sent with recall vs. sending the full history, and report both numbers.
- [ ] **Latency:** record recall latency.

Put the measurements in `docs/results.md` (create it when you run the demo).
