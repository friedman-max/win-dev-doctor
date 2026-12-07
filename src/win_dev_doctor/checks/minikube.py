"""Check that Minikube is on PATH."""

from __future__ import annotations

import shutil
import subprocess

from win_dev_doctor.models import BaseCheck, CheckResult, Status


def _minikube_version(executable: str) -> str | None:
    try:
        proc = subprocess.run(
            [executable, "version", "--short"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    output = proc.stdout.strip()
    return output.splitlines()[0] if output else None


class MinikubeCheck(BaseCheck):
    id = "minikube"
    name = "Minikube"
    category = "toolchain"
    description = "Check whether Minikube is on PATH and report its version."
    order = 60

    def run(self) -> CheckResult:
        executable = shutil.which("minikube")
        if not executable:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.INFO,
                summary="minikube is not installed or not on PATH (skipped)",
                fix_hint="Install Minikube and ensure its executable directory is on PATH.",
            )

        version = _minikube_version(executable)
        if version is None:
            return CheckResult(
                check_id=self.id,
                name=self.name,
                category=self.category,
                status=Status.WARN,
                summary="minikube is on PATH but its version could not be read",
                fix_hint="Run `minikube version --short` in a terminal to diagnose the error.",
            )

        return CheckResult(
            check_id=self.id,
            name=self.name,
            category=self.category,
            status=Status.OK,
            summary=f"minikube is installed ({version})",
        )
