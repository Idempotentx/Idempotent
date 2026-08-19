"""Finds pods currently stuck in CrashLoopBackOff."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class CrashingPod:
    namespace: str
    pod_name: str
    container_name: str
    restart_count: int


def find_crashlooping_pods(namespace: str | None = None) -> list[CrashingPod]:
    """Runs `kubectl get pods -o json` and returns every container currently
    reported as waiting with reason CrashLoopBackOff.
    """
    cmd = ["kubectl", "get", "pods", "-o", "json"]
    cmd += ["-n", namespace] if namespace else ["--all-namespaces"]

    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)

    crashing: list[CrashingPod] = []
    for pod in data.get("items", []):
        pod_namespace = pod["metadata"]["namespace"]
        pod_name = pod["metadata"]["name"]
        for status in pod.get("status", {}).get("containerStatuses", []):
            waiting = status.get("state", {}).get("waiting", {})
            if waiting.get("reason") == "CrashLoopBackOff":
                crashing.append(
                    CrashingPod(
                        namespace=pod_namespace,
                        pod_name=pod_name,
                        container_name=status["name"],
                        restart_count=status.get("restartCount", 0),
                    )
                )
    return crashing
