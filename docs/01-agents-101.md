# Agents 101

## What Is an Agent?

A regular LLM call is **stateless and one-shot**: you send a prompt, it returns a response, done.

An agent is different. It runs in a **loop**:

```
while goal_not_met:
    observation = read_current_state()
    thought     = llm.think(observation, tools_available)
    action      = thought.chosen_tool
    result      = action.execute()
    observation = result  # loop back
```

The agent decides at each step whether to use a tool, use another tool, or stop and return a final answer.

## The Three Building Blocks

### 1. The Model (LLM)
Claude reads the current context and decides what to do next. It chooses from the available tools or decides it's done.

### 2. Tools
Tools are functions the model can call. They're how the agent interacts with the real world:

| Tool Type | Examples |
|---|---|
| Read/Search | Search Gmail, query Supabase, list files |
| Write/Mutate | Label emails, insert DB row, create GitHub issue |
| Compute | Run Python, call an API, parse a PDF |
| Delegate | Spawn another agent (sub-agent) |

The key insight: **tools are the agent's hands**. The LLM is the brain; tools let it act.

### 3. The Loop (Agentic Runtime)
Something has to keep running the model → tool → model cycle. That's the runtime. It can be:

- **Claude Code** — the CLI runs this loop for you, with full computer access
- **Your own Python script** — manual loop with the Anthropic SDK
- **GitHub Actions** — GitHub runs the loop on a schedule or trigger
- **A framework** — LangGraph, CrewAI, AutoGen, etc.

## How Claude Uses Tools

Claude doesn't randomly pick tools. It uses a structured format:

```python
# You define a tool like this
tools = [{
    "name": "search_gmail",
    "description": "Search Gmail for emails matching a query",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Gmail search query"}
        },
        "required": ["query"]
    }
}]

# Claude responds with either text OR a tool_use block
response = client.messages.create(
    model="claude-opus-4-8",
    tools=tools,
    messages=[{"role": "user", "content": "Find all unread emails from recruiters"}]
)

if response.stop_reason == "tool_use":
    # Claude wants to use a tool — execute it, feed result back
    tool_call = response.content[0]
    result = execute_tool(tool_call.name, tool_call.input)
    # then loop: send result back to Claude, get next action
```

## Agent vs. Chain vs. Workflow

| Pattern | Control Flow | Best For |
|---|---|---|
| **Workflow** | You hardcode every step | Predictable, repetitive tasks |
| **Chain** | Fixed sequence of LLM calls | Multi-step transforms with known structure |
| **Agent** | LLM decides what to do next | Open-ended tasks, unknown number of steps |

Use the simplest thing that works. An agent is powerful but also harder to debug and more expensive. Don't use an agent when a 3-step chain is enough.

## When to Use Each

**Use a workflow when:** you know the exact steps (e.g., "classify this email → label it → move it")

**Use a chain when:** each step's output feeds the next but you control the sequence (e.g., summarize → translate → format)

**Use an agent when:** you don't know how many steps it'll take, or the path depends on what the agent discovers (e.g., "research this company and find the right contact")

## The Most Important Concept: Context Window as Working Memory

The agent's only "memory" during a run is its context window. Everything it knows right now — the original task, every tool call, every result — is in that window.

This means:
- Long agent runs can **exhaust the context window** → always summarize intermediate results
- Agents can **lose the thread** if you stuff too much in → keep context tight
- You can give agents **persistent memory** by writing to files, databases, or the repo itself

## Claude-Specific Tips

1. **Use claude-opus-4-8 for agents** — it's the best at multi-step reasoning and tool use
2. **Use `claude-haiku-4-5` for cheap sub-tasks** — classification, formatting, quick checks
3. **Set `max_tokens` explicitly** — agents can generate a lot; cap it
4. **Use system prompts to define the agent's role** — what it is, what it should NOT do
5. **Prompt for structured output** — ask Claude to return JSON so you can parse results reliably
