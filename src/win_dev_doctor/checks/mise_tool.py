"""Check that mise (development tool manager) is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _mise_version(executable: str) -> str | None:
    try:
        proc = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return None
    if proc.returncode != 0:
        return None
    output = proc.stdout.strip() or proc.stderr.strip()
    return output.splitlines()[0] if output else None


class MiseCheck(BaseCheck):
    id = "mise"
    name = "mise"
    category = "toolchain"
    description = "Check whether mise (development tool manager) is on PATH and report its version."
    order = 63

    def run(self) -> CheckResult:
        executable = shutil.which("mise")
        if not executable:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="mise is not installed or not on PATH (skipped)",
                fix_hint="Install mise with `winget install jdx.mise`, then open a new terminal.",
            )

        version = _mise_version(executable)
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="mise is on PATH but `mise --version` could not be read",
                fix_hint="Run `mise --version` in a terminal to see the error, or reinstall mise.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"mise is installed ({version})",
        )
