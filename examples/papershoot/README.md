# Papershoot Agent Examples

Agents that extend the papershoot-watcher classifier — batch processing, quality review, tag correction.

## Context

The papershoot-watcher project already has a classifier CLI that uses Claude vision to tag photos. These agents extend it with:
- Batch processing with cost controls
- A reviewer agent that audits classifier output
- A re-tagging agent for photos the classifier got wrong

## Setup

```bash
pip install anthropic python-dotenv pillow
```

Required env vars:
```
ANTHROPIC_API_KEY=...
SUPABASE_URL=...           # same project: bsxfbahpmsodyspxtmxq
SUPABASE_SERVICE_KEY=...
```

## Agent

### `batch_classifier_agent.py`

Multi-agent quality pipeline:
1. **Classifier** (Haiku vision): tags photos cheaply at scale
2. **Reviewer** (Opus vision): samples 20% of output, checks for errors
3. **Re-tagger**: sends flagged photos back to Opus for a second opinion
4. **Writer**: commits results to Supabase

Cost control built-in: Haiku for the bulk, Opus only for review and edge cases.
