"""Tests for the mise toolchain check."""

from __future__ import annotations

import subprocess

import pytest

from win_dev_doctor.checks import mise_tool
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

EXECUTABLE = r"C:\Dev Tools\mise.exe"
VERSION = "2026.10.4 windows-x64"


def test_missing_mise_does_not_launch_process(monkeypatch) -> None:
    def which(binary: str) -> None:
        assert binary == "mise"

    def unexpected_run(*args, **kwargs) -> None:
        pytest.fail("Missing mise should not start a subprocess")

    monkeypatch.setattr(mise_tool.shutil, "which", which)
    monkeypatch.setattr(mise_tool.subprocess, "run", unexpected_run)

    result = mise_tool.MiseCheck().run()

    assert result.status is Status.INFO
    assert "not installed" in result.summary


@pytest.mark.parametrize(
    ("stdout", "stderr"),
    [(f"{VERSION}\nmore output\n", ""), (" \n", f"{VERSION}\nmore output\n")],
)
def test_resolved_mise_reports_first_version_line(monkeypatch, stdout, stderr) -> None:
    monkeypatch.setattr(mise_tool.shutil, "which", lambda _: EXECUTABLE)

    def run(args, **kwargs):
        assert args == [EXECUTABLE, "--version"]
        assert kwargs["timeout"] == 3
        return subprocess.CompletedProcess(args, 0, stdout, stderr)

    monkeypatch.setattr(mise_tool.subprocess, "run", run)

    result = mise_tool.MiseCheck().run()

    assert result.status is Status.OK
    assert result.summary == f"mise is installed ({VERSION})"


@pytest.mark.parametrize(
    "response",
    [
        subprocess.CompletedProcess([], 1, VERSION, "failed"),
        subprocess.CompletedProcess([], 0, " ", ""),
        OSError("cannot start"),
        subprocess.TimeoutExpired([EXECUTABLE, "--version"], 3),
    ],
)
def test_unreadable_version_is_a_warning(monkeypatch, response) -> None:
    monkeypatch.setattr(mise_tool.shutil, "which", lambda _: EXECUTABLE)

    def run(*args, **kwargs):
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(mise_tool.subprocess, "run", run)

    result = mise_tool.MiseCheck().run()

    assert result.status is Status.WARN
    assert "could not be read" in result.summary


def test_check_is_discovered() -> None:
    assert "mise" in {check.id for check in discover_checks()}
