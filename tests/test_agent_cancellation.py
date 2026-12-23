import asyncio

from backend.api import main


def test_agent_run_can_be_cancelled_and_is_recorded(tmp_path, monkeypatch):
    monkeypatch.setenv("MODX_DATABASE_PATH", str(tmp_path / "agent.sqlite3"))
    main.init_db()
    started = asyncio.Event()

    async def slow_run(workspace_id, task, provider_id=None):
        started.set()
        await asyncio.sleep(60)

    monkeypatch.setattr(main, "run_task", slow_run)

    async def scenario():
        run_id = "test-cancel-run"
        request = main.AgentTaskRequest(
            workspace_id="workspace-test",
            task="Wait until cancelled",
            run_id=run_id,
            timeout_seconds=30,
        )
        running = asyncio.create_task(main.agent_run(request))
        await asyncio.wait_for(started.wait(), timeout=1)
        response = await main.cancel_agent_run(run_id)
        result = await asyncio.wait_for(running, timeout=1)
        assert response["status"] == "cancellation_requested"
        assert result["status"] == "cancelled"
        assert result["run_id"]

    asyncio.run(scenario())
    history = main.list_agent_runs(5)
    assert history[0]["status"] == "cancelled"
    assert history[0]["task"] == "Wait until cancelled"
