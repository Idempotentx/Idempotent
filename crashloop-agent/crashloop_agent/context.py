"""Gathers diagnostic context for a crashing pod: events + previous crash logs."""
from __future__ import annotations

import subprocess

from .watcher import CrashingPod

LOG_TAIL_LINES = 100


def gather_context(pod: CrashingPod) -> str:
    """Returns `kubectl describe` output plus the last crash's logs, trimmed.

    Both matter: `describe` carries events, resource limits and config —
    `logs --previous` carries the actual reason the container exited. Most
    people only check one of the two.
    """
    describe = _run(["kubectl", "describe", "pod", pod.pod_name, "-n", pod.namespace])
    logs = _run(
        [
            "kubectl", "logs", pod.pod_name,
            "-n", pod.namespace,
            "-c", pod.container_name,
            "--previous",
            f"--tail={LOG_TAIL_LINES}",
        ]
    )

    return (
        f"=== kubectl describe pod {pod.pod_name} -n {pod.namespace} ===\n"
        f"{describe}\n\n"
        f"=== kubectl logs {pod.pod_name} -n {pod.namespace} "
        f"-c {pod.container_name} --previous (last {LOG_TAIL_LINES} lines) ===\n"
        f"{logs}"
    )


def _run(cmd: list[str]) -> str:
    result = subprocess.run(cmd, capture_output=True, text=True)
    # A non-zero exit is expected sometimes (e.g. no previous logs yet on the
    # very first crash) — surface it as context instead of raising.
    return result.stdout if result.returncode == 0 else f"[command failed: {result.stderr.strip()}]"
