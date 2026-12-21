# Contracts between members

These are the only things members may depend on from each other. Defined in `src/memorybrain/shared/`.

| Provider | Interface | Used by | Methods |
|---|---|---|---|
| Member 2 | `MemoryRepository` | M3, M4 | `add`, `get`, `list`, `update`, `set_status`, `search_keywords`, `delete` |
| Member 2 | `SourceRepository` | M3 | `add`, `get`, `delete_if_orphan` |
| Member 2 | `HistoryRepository` | M3, M4 | `add`, `list_for_memory`, `list_for_project`, `redact_memory` |
| Member 2 | `ForgetService` | M1, M4 | `forget(ForgetRequest) -> ForgetResult` |
| Member 3 | `RememberService` | M1 | `remember(RememberRequest) -> RememberResult` |
| Member 4 | `RecallService` | M1 | `recall(RecallRequest) -> RecallResult` |

## Behaviour rules everyone relies on
- **Statuses:** only `ACTIVE` memories are ever recalled. `PENDING` waits for approval. `OUTDATED` is kept for history.
- **Untrusted input:** `SourceKind.EXTERNAL` must never become `ACTIVE` without user approval (Member 3 enforces it, Member 4 shows the approval button).
- **Abstention:** if nothing relevant is found, `RecallResult.abstained` is true and the tool says so. It never guesses.
- **Deletion is real:** forget removes the memory, its keyword/index rows, its raw source (if unused) and the text in its history (Member 2).
- **No cross-feature imports.** Use these interfaces.

## How to change a contract
Open a pull request that touches `shared/` only, tag all four members, and merge after all approve.
Then each member updates their code.
