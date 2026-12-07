"""Windows PATH checks for global JS executables; don't run any package managers."""

from __future__ import annotations

import subprocess

import pytest

from win_dev_doctor.checks import js_globals
from win_dev_doctor.models import Status
from win_dev_doctor.registry import discover_checks

TOOLS = r"C:\Tools"


def mock_managers(monkeypatch, outputs, path=TOOLS):
    monkeypatch.setattr(js_globals.sys, "platform", "win32")
    monkeypatch.setenv("PATH", path)
    monkeypatch.setattr(
        js_globals.shutil, "which", lambda tool: TOOLS + "\\" + tool + ".cmd" if tool in outputs else None
    )
    calls = []

    def run(args, **kwargs):
        manager = js_globals.ntpath.basename(args[0]).removesuffix(".cmd")
        calls.append(args)
        assert kwargs["timeout"] == 3
        assert kwargs["env"]["COREPACK_ENABLE_NETWORK"] == "0"
        assert kwargs["env"]["COREPACK_ENABLE_AUTO_PIN"] == "0"
        assert kwargs["env"]["npm_config_manage_package_manager_versions"] == "false"
        response = outputs[manager]
        if isinstance(response, Exception):
            raise response
        code, stdout = response
        return subprocess.CompletedProcess(args, code, stdout, "diagnostic noise")

    monkeypatch.setattr(js_globals.subprocess, "run", run)
    return calls


def test_windows_path_comparison_uses_actual_global_directories(monkeypatch):
    path = TOOLS + r';"c:/global/npm/" ;%PNPM_HOME%\bin;c:\global\Yarn\bin'
    monkeypatch.setenv("PNPM_HOME", r"C:\Global\pnpm")
    calls = mock_managers(
        monkeypatch,
        {
            "npm": (0, "C:\\Global\\npm\r\n"),
            "pnpm": (0, "C:\\Global\\pnpm\\bin\r\n"),
            "yarn": (0, "C:\\Global\\Yarn\\bin\r\n"),
        },
        path,
    )

    result = js_globals.JSGlobalsCheck().run()

    assert result.status is Status.OK
    assert calls == [
        [TOOLS + r"\npm.cmd", "prefix", "-g"],
        [TOOLS + r"\pnpm.cmd", "bin", "-g"],
        [TOOLS + r"\yarn.cmd", "global", "bin"],
    ]


def test_passes_only_exact_path_entries_and_names_missing_paths(monkeypatch):
    mock_managers(monkeypatch, {"npm": (0, r"C:\Global\npm")}, TOOLS + r";C:\Global\npm-old")
    result = js_globals.JSGlobalsCheck().run()
    assert result.status is Status.WARN
    assert result.details == [r"npm: C:\Global\npm (missing from PATH)"]
    assert "Windows user PATH" in result.fix_hint


@pytest.mark.parametrize(
    "response", [(1, ""), (0, ""), (0, r"\only-root"), subprocess.TimeoutExpired("pnpm", 3)]
)
def test_unavailable_directory_is_not_reported_missing(monkeypatch, response):
    mock_managers(monkeypatch, {"pnpm": response})
    result = js_globals.JSGlobalsCheck().run()
    assert result.status is Status.INFO
    assert result.details == ["pnpm: global directory unavailable or unsupported"]


def test_no_current_directory_shim_is_executed(monkeypatch):
    calls = mock_managers(monkeypatch, {}, TOOLS)
    monkeypatch.setattr(js_globals.shutil, "which", lambda _: r"C:\Project\npm.cmd")
    assert js_globals.JSGlobalsCheck().run().status is Status.INFO
    assert not calls


def test_discovered_and_skips_non_windows(monkeypatch):
    (check,) = discover_checks(["js-globals"])
    monkeypatch.setattr(js_globals.sys, "platform", "linux")
    assert check.run().summary == "Skipped (Windows-only)"
