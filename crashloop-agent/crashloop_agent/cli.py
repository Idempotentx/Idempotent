"""Entry point: `python -m crashloop_agent.cli [--once | --watch] [--interval N]`"""
from __future__ import annotations

import argparse
import time

from .context import gather_context
from .diagnose import diagnose
from .watcher import CrashingPod, find_crashlooping_pods

SEEN: set[tuple[str, str]] = set()


def report(pod: CrashingPod) -> None:
    print(
        f"\n--- CrashLoopBackOff detected: {pod.namespace}/{pod.pod_name} "
        f"({pod.container_name}, restarts={pod.restart_count}) ---"
    )
    context = gather_context(pod)
    result = diagnose(context)

    print(f"  root cause   : {result.root_cause}")
    print(f"  confidence   : {result.confidence}")
    print(f"  evidence     : {result.evidence}")
    print(f"  suggested fix: {result.suggested_fix}")
    print(f"  verify with  : {result.verify_command}")
    print("  (read-only — nothing above has been applied to your cluster)")


def run_once(namespace: str | None) -> None:
    pods = find_crashlooping_pods(namespace)
    if not pods:
        print(
            "No pods currently in CrashLoopBackOff.\n"
            "Note: CrashLoopBackOff is itself a transient waiting state — a "
            "crash-looping pod cycles through Running/Error/CrashLoopBackOff "
            "repeatedly, so a single snapshot can land between windows even "
            "while a pod is actively crash-looping. If you know something's "
            "broken, use --watch instead of --once so it can't be missed."
        )
        return
    for pod in pods:
        report(pod)


def run_watch(namespace: str | None, interval: int) -> None:
    print(f"Watching for CrashLoopBackOff every {interval}s. Ctrl+C to stop.")
    while True:
        for pod in find_crashlooping_pods(namespace):
            key = (pod.namespace, pod.pod_name)
            if key not in SEEN:
                SEEN.add(key)
                report(pod)
        time.sleep(interval)


def main() -> None:
    parser = argparse.ArgumentParser(description="Diagnose CrashLoopBackOff pods with Claude.")
    parser.add_argument("--namespace", "-n", default=None, help="Limit to one namespace (default: all)")
    parser.add_argument("--interval", type=int, default=30, help="Poll interval in seconds for --watch")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--once", action="store_true", help="Scan once and exit")
    mode.add_argument("--watch", action="store_true", help="Poll continuously")
    args = parser.parse_args()

    if args.once:
        run_once(args.namespace)
    else:
        run_watch(args.namespace, args.interval)


if __name__ == "__main__":
    main()
