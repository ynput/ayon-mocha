"""Tests for starting a new workfile in Mocha Pro."""
from __future__ import annotations

import sys
from typing import Iterator
from unittest.mock import MagicMock, call

import pytest

pytest.importorskip("ayon_core")

MOCHA_MODULES = ("mocha", "mocha.exporters", "mocha.project", "mocha.ui")


@pytest.fixture
def mocha_process(monkeypatch: pytest.MonkeyPatch) -> Iterator[MagicMock]:
    """Mock the Mocha Pro API, starting and quitting Mocha Pro.

    Yields:
        MagicMock: Records calls of 'popen' and 'q_application'.

    """
    for name in MOCHA_MODULES:
        monkeypatch.setitem(sys.modules, name, MagicMock())
    loaded_modules = set(sys.modules)

    from ayon_mocha.api import lib

    process = MagicMock()
    monkeypatch.setattr(lib.subprocess, "Popen", process.popen)
    monkeypatch.setattr(lib, "QApplication", process.q_application)
    yield process

    for name in set(sys.modules) - loaded_modules:
        if name.startswith("ayon_mocha"):
            del sys.modules[name]


def test_create_new_workfile(
        mocha_process: MagicMock, monkeypatch: pytest.MonkeyPatch) -> None:
    """Mocha Pro restarts without a project in the new context."""
    from ayon_core.host.interfaces import NewWorkfileOptionalData
    from ayon_mocha.api import MochaProHost

    monkeypatch.setenv("AYON_PROJECT_NAME", "test")
    monkeypatch.setenv("AYON_FOLDER_PATH", "/shots/sh010")
    monkeypatch.setenv("AYON_TASK_NAME", "track")
    monkeypatch.setenv("AYON_WORKDIR", "/work/sh010/track")
    project = sys.modules["mocha.project"].get_current_project.return_value

    MochaProHost().create_new_workfile_with_context(
        {"path": "/shots/sh020"},
        {"name": "comp"},
        prepared_data=NewWorkfileOptionalData(
            project_entity={"name": "test"},
            anatomy=MagicMock(),
            project_settings={},
            workdir="/work/sh020/comp",
        ),
    )

    (cmd,), kwargs = mocha_process.popen.call_args
    assert cmd == [sys.executable]
    assert kwargs["env"]["AYON_FOLDER_PATH"] == "/shots/sh020"
    assert kwargs["env"]["AYON_TASK_NAME"] == "comp"
    assert kwargs["env"]["AYON_WORKDIR"] == "/work/sh020/comp"
    assert mocha_process.mock_calls[-1] == (
        call.q_application.instance().quit())
    project.save.assert_not_called()
    project.save_as.assert_not_called()
