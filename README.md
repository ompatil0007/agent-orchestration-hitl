# Agent Orchestration with Tools, Memory & Human-in-the-Loop

Explicit agent state machine with tool routing, persistent memory, approval gates for risky actions, and full tracing.

Built by [Om K. Patil](https://github.com/ompatil0007) as part of a six-project
AI Engineer skills series (RAG, Agents, LLMOps, Evals, Fine-tuning, Guardrails).

## Features
- Planner -> tool execution with explicit state transitions
- Risky tools (send/delete) blocked until human approval
- Memory + JSON state persistence/resume
- AST-whitelisted calculator (never eval)
- Per-step trace for debugging and audit

## Run
```bash
python3 agent.py                      # demo
python3 -m unittest discover -s tests -v
```

No dependencies, no API keys, works offline. Python 3.10+.

## Honest scope
This is a focused, testable implementation of the core mechanics — not a
hosted product. Production swaps (neural embeddings, LLM planner/generator,
real datasets) are noted in the code where they belong. Any synthetic data or
estimated figures are labelled as such; no performance metrics are invented.

## License
MIT (c) 2026 Om K. Patil
