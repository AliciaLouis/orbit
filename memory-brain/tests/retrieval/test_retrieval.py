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

def test_recall_does_not_cross_project(c):
    c.engine.remember(RememberRequest(
        text="We use PostgreSQL for the database.",
        project_id="project-A"
    ))

    result = c.retrieval.recall(RecallRequest(
        query="which database do we use?",
        project_id="project-B"
    ))

    assert result.abstained
