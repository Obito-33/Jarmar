from __future__ import annotations

import pytest

from backend.agent import safe_path
from backend.workspaces import WorkspaceError


def test_safe_path_accepts_normal_project_file() -> None:
    assert safe_path("src/main.py") == "src/main.py"


@pytest.mark.parametrize("value", ["../secret.txt", "/etc/passwd", ".env", "src/.hidden", ".git/config", "node_modules/pkg/index.js"])
def test_safe_path_blocks_escape_and_sensitive_paths(value: str) -> None:
    with pytest.raises(WorkspaceError):
        safe_path(value)
