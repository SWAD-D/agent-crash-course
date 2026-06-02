# Orchestration, Coordination, Sequencing (OCS)

When one agent isn't enough, you need multiple agents working together. That's **orchestration**.

## The Three Concepts

### O — Orchestration
**Who directs the work?**

An orchestrator is an agent (or a script) that breaks down a goal into sub-tasks and assigns them to worker agents.

```
Orchestrator: "Research Trevor's job search targets"
    ├── Worker A: "Find 10 companies in SF hiring GTM leads"
    ├── Worker B: "For each company, find the hiring manager"
    └── Worker C: "Draft a personalized outreach email for each"
```

The orchestrator may itself be a Claude instance — it uses "spawn agent" as a tool.

### C — Coordination
**How do agents communicate?**

Agents can't share memory directly. They coordinate through:

| Mechanism | How It Works | Best For |
|---|---|---|
| **Sequential handoff** | Agent A's output → Agent B's input | Linear pipelines |
| **Shared state (DB/file)** | Agents read/write to a common store | Parallel workers |
| **Message queue** | Agents publish/subscribe to events | Event-driven |
| **Supervisor polling** | Orchestrator checks worker status | Fan-out jobs |

The simplest form of coordination is just **passing text**: Agent A returns a string, you feed that string into Agent B's prompt.

### S — Sequencing
**In what order do agents run?**

| Pattern | Description | Diagram |
|---|---|---|
| **Sequential** | A → B → C, each depends on the last | `A → B → C` |
| **Parallel** | A, B, C run at the same time | `A ⟶ merge`<br>`B ⟶ merge`<br>`C ⟶ merge` |
| **Fan-out/Fan-in** | One input → N workers → one aggregator | `input → [A,B,C] → aggregate` |
| **Conditional** | Next agent depends on current result | `A → if X: B, else: C` |
| **Loop** | Re-run agents until a condition is met | `A → check → loop if not done` |

## The Four Core Patterns (with Code Sketches)

### Pattern 1: Sequential Chain
```python
# Each step depends on the previous
result_1 = agent_summarize(email_thread)
result_2 = agent_classify(result_1)          # classify the summary
result_3 = agent_draft_reply(result_2)       # draft reply for classified type
```
Simple. No parallelism. Easy to debug.

### Pattern 2: Fan-Out (Parallel Workers)
```python
import asyncio

async def research_company(company: str) -> dict:
    return await claude_call(f"Research {company}")

# Run all at the same time
results = await asyncio.gather(*[
    research_company(c) for c in companies
])

# Aggregate
summary = agent_aggregate(results)
```
Faster for independent tasks. Each worker gets the same tools.

### Pattern 3: Supervisor / Worker
```python
# Supervisor decides what to do
supervisor = Claude(system="You are a project manager. Break down goals into tasks.")
tasks = supervisor.plan(goal="Prep for my D&D session tonight")
# → ["Recap last session", "Generate NPC dialogue", "Create encounter map"]

# Workers execute
for task in tasks:
    worker = Claude(system="You execute one task precisely.")
    result = worker.execute(task)
    shared_db.write(task, result)

# Supervisor reviews
final = supervisor.review(shared_db.read_all())
```
Powerful for complex goals. The supervisor can re-plan if a worker fails.

### Pattern 4: Critic / Refiner Loop
```python
draft = agent_writer("Write a session recap for the Ravenloft campaign")

for _ in range(3):  # max 3 refinement rounds
    critique = agent_critic(draft)
    if critique.score > 8:
        break
    draft = agent_writer(f"Revise this draft based on: {critique.feedback}")
```
Great for quality-sensitive outputs. The critic is cheaper (Haiku); the writer is smarter (Opus).

## Multi-Agent Communication: The Envelope Pattern

When passing data between agents, wrap it in a structured envelope:

```python
@dataclass
class AgentMessage:
    task_id: str           # so agents can coordinate on the same task
    from_agent: str        # who sent this
    payload: dict          # the actual data
    confidence: float      # 0-1, did the agent feel sure?
    requires_human: bool   # flag if agent hit its limits
```

This makes it easy to:
- Route messages conditionally
- Log the full trace for debugging
- Know when to escalate to a human

## Shared State: Using the Repo as Agent Memory

GitHub repos make excellent shared state for agents:

```
agent-crash-course/
└── state/
    ├── tasks/
    │   ├── task_001.json    ← orchestrator writes this
    │   └── task_001_result.json  ← worker writes this
    └── memory/
        └── campaign_notes.md   ← D&D agent's persistent context
```

Agent A writes `task_001.json`. Agent B (triggered by the file appearing) reads it and writes the result. The git history is a perfect audit trail.

## Cost Control in Multi-Agent Systems

Multi-agent systems multiply your API costs. Rules:
1. **Use Haiku for cheap work** (classification, validation, routing)
2. **Use Opus only where it matters** (complex reasoning, final synthesis)
3. **Cache aggressively** — if multiple agents share a large context (e.g., campaign notes), use prompt caching
4. **Set max_tokens on every call** — runaway generation is expensive
5. **Add circuit breakers** — if a task loop runs more than N iterations, stop and alert

```python
MAX_ITERATIONS = 10

def run_agent_loop(goal: str):
    for i in range(MAX_ITERATIONS):
        result = step(goal)
        if result.done:
            return result
    raise AgentError(f"Did not converge in {MAX_ITERATIONS} steps")
```
