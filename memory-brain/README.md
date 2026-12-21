# MemoryBrain

A local memory layer for MCP-compatible IDE agents. It exposes three tools, **remember**, **recall** and
**forget**, and keeps project knowledge correct over time: it updates changed decisions, tracks sources,
distrusts external content, says "I don't know", and deletes for real.

The project ships as a **working skeleton**: every part already works in a basic form, so the four of you can
integrate on day one and then replace your stub with the real thing.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate
make install        # pip install -e ".[dev]"
make test           # 9 tests should pass
make mcp            # start the MCP server (stdio)
make dashboard      # http://127.0.0.1:8765
```
Connect an IDE agent (check your client's docs for the exact syntax). For Claude Code, for example:
`claude mcp add memorybrain -- python -m memorybrain.main`. Any MCP client needs the command
`python -m memorybrain.main`.

> The MCP SDK is pinned to `<2` because v2 renamed `FastMCP`. Upgrade as a team, not mid-project.

## Structure
```
src/memorybrain/
├── main.py                  # Member 1: starts the MCP server
├── container.py             # Member 1: wires every service together
├── config.py                # settings from environment variables
│
├── shared/                  # CONTRACTS: all four members must approve changes
│   ├── types.py             #   Memory, Source, requests/results, enums
│   ├── interfaces.py        #   Protocols each member must implement
│   ├── text.py              #   tokenizer, token estimate
│   └── errors.py
│
├── lib/                     # Member 2
│   ├── db.py                #   connection + migrations
│   └── migrations/001_init.sql
│
└── features/
    ├── mcp_server/          # MEMBER 1
    │   ├── server.py        #   remember / recall / forget tools
    │   ├── handlers/        #   one function per tool (easy to test)
    │   └── utils/project.py #   which project is the agent in?
    │
    ├── storage/             # MEMBER 2
    │   ├── repositories/    #   memory, source, history, project (SQLite)
    │   └── services/deletion_service.py   # forget: delete memory + index + source
    │
    ├── intelligence/        # MEMBER 3
    │   ├── memory_engine.py #   extract > classify > score > dedupe > contradict > decide > write
    │   └── services/        #   extraction, classification, scoring, duplicate,
    │                        #   contradiction, decision
    │
    ├── retrieval/           # MEMBER 4
    │   ├── retrieval_service.py
    │   └── services/        #   search, ranking, token_budget
    └── dashboard/           # MEMBER 4
        ├── app.py           #   FastAPI routes
        └── templates/
tests/                       # one folder per member
docs/                        # architecture, contracts, demo checklist
```

## Who owns what

| Member | Folder | Already works (stub) | Your first tasks |
|---|---|---|---|
| **1. MCP server and integration** | `features/mcp_server/`, `container.py`, `main.py` | 3 tools, handlers, container wiring | Test with two real IDE agents; write the connection docs for each; stable project id from git remote; friendly error messages |
| **2. Database and storage** | `features/storage/`, `lib/` | Schema, CRUD, keyword index, deletion with source and history cleanup | Add FTS5 (and clean it on delete); pagination; a deletion verification step and receipt; indexes and constraints review |
| **3. Memory intelligence** | `features/intelligence/` | Sentence extraction, keyword classification, fixed scores, word-overlap duplicate and contradiction | Better extraction (LLM or rules); **subject/attribute/value contradiction detection**; smarter confidence; "not worth keeping" rule |
| **4. Retrieval and dashboard** | `features/retrieval/`, `features/dashboard/` | Keyword search, ranking, token budget, list/approve/delete UI | Detail page with sources and history; conflicts page; edit memory; recency in ranking; token savings vs full history |

## Rules for working in parallel
1. **Contracts first.** `shared/` is frozen after day 1. A change needs all four approvals (see `CODEOWNERS`).
2. **Features never import each other.** Depend on `shared/interfaces.py`. Only `container.py` knows the concrete classes.
3. **Stay in your folder.** If you need something from another member, ask them to extend the interface in `shared/`.
4. **Every change keeps `make test` green.** Add a test next to your change.
5. **Branches:** `m1/...`, `m2/...`, `m3/...`, `m4/...`. Merge to `main` through pull requests.
6. **Never write secrets or real project data into tests or commits.** `data/*.db` is git-ignored.

## How a request flows
```
remember: tool -> handle_remember -> MemoryEngine -> (SourceRepo, MemoryRepo, HistoryRepo)
recall:   tool -> handle_recall   -> RetrievalService -> MemoryRepo.search_keywords
forget:   tool -> handle_forget   -> DeletionService  -> (MemoryRepo, SourceRepo, HistoryRepo)
```
The dashboard calls the same services through the same container.

## Definition of done (from the problem statement)
See `docs/demo-checklist.md`.
