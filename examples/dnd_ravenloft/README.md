# D&D Ravenloft Agent Examples

Agents that augment the Ravenloft campaign app — session prep, NPC generation, lore consistency.

## Setup

```bash
pip install anthropic python-dotenv
```

Required env vars:
```
ANTHROPIC_API_KEY=...
CAMPAIGN_NOTES_DIR=./campaign_notes   # directory of .md session notes
```

## Agents

### `session_recap_agent.py`
Takes raw session notes (bullet points, stream-of-consciousness) and produces a polished recap in the style of a gothic narrative. Uses a two-agent chain: summarize → dramatize.

### `npc_oracle_agent.py`
Multi-agent system for NPC interactions:
- **Oracle** (Opus): maintains NPC personality, decides what the NPC knows and will reveal
- **Voice** (Haiku): generates the actual dialogue in character
- **Memory** (file): persists NPC state across sessions

This demonstrates the supervisor/worker pattern with persistent file memory.
