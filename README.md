# Idempotent

AI agents for DevOps and platform engineers — the exact code from every video on [the Idempotent YouTube channel](https://www.youtube.com/@Idempotentx).

Free to clone, run, and adapt. This isn't a product — it's what's shown on screen, so you can run it against your own infrastructure instead of just watching it.

## What's here

| Folder | Video |
|---|---|
| [`crashloop-agent/`](./crashloop-agent) | I Built an AI Agent That Fixes CrashLoopBackOff Before I Even See the Alert |

## crashloop-agent

A read-only diagnostic agent for Kubernetes `CrashLoopBackOff` pods. It:

1. Watches for pods stuck in `CrashLoopBackOff`
2. Pulls the pod's events (`kubectl describe`) and the previous crash's logs (`kubectl logs --previous`)
3. Sends that context to Claude and asks for a structured diagnosis: root cause, confidence, evidence, and the exact command to verify or apply the fix

**It never modifies your cluster.** It only reads and prints — you review and apply the fix yourself. That's a deliberate design choice: an agent that's confidently wrong is far more dangerous than one that's slow, and this one is built to say "low confidence" rather than guess.

### Requirements
- Python 3.10+
- `kubectl` configured against a cluster you have read access to
- An [Anthropic API key](https://console.anthropic.com/) exported as `ANTHROPIC_API_KEY`

### Setup
```bash
git clone https://github.com/Idempotentx/Idempotent.git
cd Idempotent/crashloop-agent
pip install -r requirements.txt
cp .env.example .env
# then edit .env and paste in your real Anthropic API key
```
`.env` is gitignored, so it never leaves your machine — `.env.example` is the version that's actually committed, with no real values in it.

### Try it against the included example failure
```bash
kubectl apply -f examples/broken-deployment.yaml
python -m crashloop_agent.cli --watch --interval 5
```
`CrashLoopBackOff` is itself a transient waiting state — the pod cycles through `Running`/`Error`/`CrashLoopBackOff` repeatedly, so `--once` can land its single snapshot between windows even while something's actively crash-looping. `--watch` polls continuously, so it can't miss it — that's the mode to reach for whenever you know something's broken, with `--once` better suited to a periodic health-check-style call (e.g. from cron) than to catching something in the act. Fix it and confirm:
```bash
kubectl set env deployment/broken-app REQUIRED_CONFIG=hello -n idempotent-demo
```

### Run it continuously
```bash
python -m crashloop_agent.cli --watch --interval 30
```

### How it works
See [`crashloop_agent/diagnose.py`](./crashloop-agent/crashloop_agent/diagnose.py) for the actual prompt sent to the model — it's deliberately short: pod events plus the last 100 lines of the previous crash's logs, nothing more. More context isn't always better context.

---

New builds every week. [Subscribe on YouTube](https://www.youtube.com/@Idempotentx) if you're the one actually on call.
