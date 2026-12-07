"""Tests for the Minikube availability check."""

from __future__ import annotations

import subprocess

import pytest

from win_dev_doctor.checks import minikube
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

EXECUTABLE = r"C:\Program Files\Minikube\minikube.exe"
VERSION = "v1.38.1"


def test_uninstalled_minikube_is_skipped(monkeypatch) -> None:
    monkeypatch.setattr(minikube.shutil, "which", lambda name: None)
    monkeypatch.setattr(
        minikube.subprocess, "run", lambda *args, **kwargs: pytest.fail("Minikube was not found on PATH")
    )
    result = minikube.MinikubeCheck().run()
    assert result.status is Status.INFO
    assert "not on PATH" in result.summary


def test_minikube_reports_short_version(monkeypatch) -> None:
    monkeypatch.setattr(minikube.shutil, "which", lambda name: EXECUTABLE if name == "minikube" else None)

    def run(args, **kwargs):
        assert args == [EXECUTABLE, "version", "--short"]
        assert kwargs["timeout"] > 0
        return subprocess.CompletedProcess(args, 0, stdout=f"{VERSION}\n", stderr="")

    monkeypatch.setattr(minikube.subprocess, "run", run)
    result = minikube.MinikubeCheck().run()
    assert result.status is Status.OK
    assert VERSION in result.summary


@pytest.mark.parametrize(
    ("exit_code", "stdout", "stderr"),
    [(1, "", "unexpected error"), (0, "\n", "warning without a version")],
)
def test_unreadable_minikube_version_warns(monkeypatch, exit_code, stdout, stderr) -> None:
    monkeypatch.setattr(minikube.shutil, "which", lambda name: EXECUTABLE)
    monkeypatch.setattr(
        minikube.subprocess,
        "run",
        lambda args, **kwargs: subprocess.CompletedProcess(args, exit_code, stdout=stdout, stderr=stderr),
    )
    result = minikube.MinikubeCheck().run()
    assert result.status is Status.WARN
    assert "minikube version --short" in (result.fix_hint or "")


@pytest.mark.parametrize("exc", [OSError("unavailable"), subprocess.TimeoutExpired("minikube", 3)])
def test_minikube_launch_error_or_timeout_warns(monkeypatch, exc) -> None:
    monkeypatch.setattr(minikube.shutil, "which", lambda name: EXECUTABLE)

    def run(args, **kwargs):
        raise exc

    monkeypatch.setattr(minikube.subprocess, "run", run)
    assert minikube.MinikubeCheck().run().status is Status.WARN


def test_minikube_is_auto_discovered() -> None:
    assert [check.id for check in discover_checks(["minikube"])] == ["minikube"]
