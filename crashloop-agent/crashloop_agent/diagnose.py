"""Sends crash context to Claude and parses back a structured diagnosis."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass

import anthropic
from dotenv import load_dotenv

load_dotenv()  # picks up ANTHROPIC_API_KEY from a local .env if present

MODEL = "claude-sonnet-5"

SYSTEM_PROMPT = """You are a Kubernetes incident diagnostician. You are given \
the `kubectl describe` output and the previous crash's logs for a pod stuck \
in CrashLoopBackOff. Diagnose the root cause.

Respond with ONLY a JSON object, no other text, matching exactly this shape:
{
  "root_cause": "one sentence, plain English",
  "confidence": "low" | "medium" | "high",
  "evidence": "the specific line(s) from the context that support this",
  "suggested_fix": "one sentence, plain English",
  "verify_command": "the exact kubectl/shell command to confirm or apply the fix"
}

If the context doesn't clearly point to one cause, say so honestly in \
root_cause and set confidence to "low" rather than guessing. Never invent \
details that aren't in the provided context — including ruling out the \
possibility that the real cause is outside the pod you were given (a \
dependency, a downstream service, a network policy) and can't be confirmed \
from this context alone. This diagnosis is read by a human before anything \
is changed — it is a suggestion, never an instruction to act.
"""


@dataclass(frozen=True)
class Diagnosis:
    root_cause: str
    confidence: str
    evidence: str
    suggested_fix: str
    verify_command: str


def diagnose(context: str) -> Diagnosis:
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": context}],
    )

    raw = response.content[0].text.strip()
    data = json.loads(raw)
    return Diagnosis(**data)
