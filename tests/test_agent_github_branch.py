import json

from backend import agent


def test_agent_can_inspect_selected_github_branch(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "_root", lambda workspace_id: ("workspace", tmp_path))
    observed = {}

    async def inspect(repository, branch=None):
        observed["repository"] = repository
        observed["branch"] = branch
        return {"selected_branch": branch, "read_only": True}

    replies = iter([
        {"reply": json.dumps({
            "plan": ["Inspect selected branch"],
            "tool": "inspect_github",
            "args": {"repository": "owner/project", "branch": "feature/demo"},
        }), "model": "test-model"},
        {"reply": json.dumps({"final": "Branch inspected", "summary": ["Read-only inspection"]}),
         "model": "test-model"},
    ])

    async def completion(messages, provider_id=None):
        return next(replies)

    monkeypatch.setattr(agent, "inspect_public_repository", inspect)
    monkeypatch.setattr(agent, "agent_completion", completion)

    import asyncio
    result = asyncio.run(agent.run_task("workspace", "Inspect feature branch"))

    assert observed == {"repository": "owner/project", "branch": "feature/demo"}
    assert result["status"] == "completed"
    assert result["final"] == "Branch inspected"
