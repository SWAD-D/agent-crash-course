# Agent Crash Course

> A hands-on reference repo for building Claude-powered agents — with real examples from projects I've built.

## What's Here

| Section | What You'll Learn |
|---|---|
| [`docs/`](docs/) | The mental models: what agents are, how orchestration works, how GitHub enables them |
| [`examples/`](examples/) | Concrete agents for Gmail, D&D Ravenloft, GTM Career OS, LifeOS, Papershoot |
| [`orchestration/`](orchestration/) | Multi-agent patterns: chains, fan-out, supervisor/worker |
| [`github_actions/`](github_actions/) | How to wire agents to GitHub's scheduler and event system |

## The 30-Second Mental Model

```
Agent = LLM + Tools + Loop

Loop:
  observe  →  think  →  act  →  observe  →  ...
  (read)      (plan)    (tool)   (result)
```

An agent isn't just a prompt. It's a program that **keeps going** until a goal is met, using tools at each step to interact with the real world.

## Quick Start

```bash
# 1. Clone this repo
git clone https://github.com/SWAD-D/agent-crash-course.git
cd agent-crash-course

# 2. Install deps
pip install anthropic python-dotenv

# 3. Set your env vars
cp .env.example .env
# edit .env with your keys

# 4. Run an example
python examples/gmail/email_triage_agent.py
```

## Key Concepts

- **[Agents 101](docs/01-agents-101.md)** — The agentic loop, tools, and how Claude reasons through tasks
- **[Orchestration](docs/02-orchestration.md)** — How to compose multiple agents (OCS: Orchestrate, Coordinate, Sequence)
- **[GitHub as Platform](docs/03-github-as-agent-platform.md)** — Using Actions, webhooks, and the repo itself as agent infrastructure

## Safety Note

The `github_actions/templates/` directory contains **templates only**. They are disabled by default. Do not enable scheduled workflows without reviewing costs first — agents that call APIs on a schedule can accumulate credits quickly.
