"""Member 4: ranking, abstention, token budget."""
from memorybrain.shared.types import RecallRequest, RememberRequest


def test_abstains_when_nothing_relevant(c):
    c.engine.remember(RememberRequest(text="We use pnpm for installs.", project_id="p"))
    result = c.retrieval.recall(RecallRequest(query="which payment provider", project_id="p"))
    assert result.abstained


def test_token_budget_limits_results(c):
    names = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet"]
    for name in names:
        c.engine.remember(RememberRequest(
            text=f"Billing queue worker {name} handles {name} invoices separately.", project_id="p"))
    big = c.retrieval.recall(RecallRequest(query="billing queue worker",
                                           project_id="p", token_budget=1000))
    small = c.retrieval.recall(RecallRequest(query="billing queue worker",
                                             project_id="p", token_budget=30))
    assert len(small.memories) < len(big.memories)
    assert small.tokens_used <= 30


def test_stem_matching_recalls_plurals_and_tenses(c):
    c.engine.remember(RememberRequest(text="Billing worker processes each invoice.", project_id="p"))
    result = c.retrieval.recall(RecallRequest(query="processing invoices", project_id="p"))
    assert not result.abstained
    assert len(result.memories) == 1


def test_mcp_call_tracking_and_dashboard_endpoint(c):
    from fastapi.testclient import TestClient
    from memorybrain.features.dashboard.app import create_app

    c.mcp_calls.log("recall", "p", "billing worker", "recalled 1 memory", tokens_used=12, duration_ms=1.5)
    calls = c.mcp_calls.list_recent("p")
    assert len(calls) == 1
    assert calls[0].tool_name == "recall"
    assert calls[0].tokens_used == 12

    client = TestClient(create_app(c))
    resp = client.get("/api/mcp-calls?project=p")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["tool_name"] == "recall"
