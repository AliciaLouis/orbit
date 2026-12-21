# Architecture

```mermaid
flowchart TD
    A["MCP-Compatible AI Clients<br/>IDE Agent 1 | IDE Agent 2"]

    A <-->|"MCP Requests / Responses"| B["MCP Server<br/>remember | recall | forget"]

    B --> C{"Request Type"}

    C -->|"Remember"| D["Memory Intelligence Engine"]
    C -->|"Recall"| E["Retrieval Engine"]
    C -->|"Forget"| F["Memory Deletion Manager"]

    subgraph INT["Memory Intelligence"]
        D --> G["Fact Extraction"]
        G --> H["Importance & Relevance Scoring"]
        H --> I["Duplicate & Contradiction Detection"]
        I --> J["Validation & Memory Decision"]
        J -->|"Store / Update"| K["Memory Record"]
        J -->|"Skip / Ask User"| L["Decision / Approval"]
    end

    K --> M[("SQLite Database")]
    L --> B

    subgraph RET["Memory Retrieval"]
        E --> N["Keyword Search"]
        N --> O["Relevance Ranking"]
        O --> P["Token Budget Filtering"]
    end

    M --> N
    P --> B

    F --> Q["Find Matching Memory"]
    Q --> R["Delete Memory & Related Index Entries"]
    R --> M

    M --> S["Dashboard"]
    S --> T["View Memories | Sources | History | Conflicts"]
    T -->|"User Edits / Deletes"| B
```

## Where each box lives in the code

| Diagram box | File |
|---|---|
| MCP Server | `features/mcp_server/server.py` |
| Memory Intelligence Engine | `features/intelligence/memory_engine.py` |
| Fact Extraction | `intelligence/services/extraction_service.py` |
| Scoring | `intelligence/services/scoring_service.py` (+ `classification_service.py`) |
| Duplicate / Contradiction | `duplicate_service.py`, `contradiction_service.py` |
| Validation and Decision | `decision_service.py` |
| SQLite Database | `lib/db.py`, `lib/migrations/001_init.sql`, `storage/repositories/` |
| Retrieval Engine | `features/retrieval/retrieval_service.py` |
| Memory Deletion Manager | `features/storage/services/deletion_service.py` |
| Dashboard | `features/dashboard/app.py` |

One simplification: the dashboard calls the services through the container, the same code path
the MCP tools use, so there is only one implementation of delete and approve.
