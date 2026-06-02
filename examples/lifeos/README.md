# LifeOS Agent Examples

Agents that extend the LifeOS behavioral OS — reflection, planning, and pattern detection across the four pillars.

## LifeOS Pillars

From the app: Body, Mind, Relationships, Life Admin.

## Agent

### `weekly_review_agent.py`

Critic/refiner loop:
1. Collector: gathers the week's data (journal entries, completed tasks, notes)
2. Reflector: identifies wins, struggles, patterns per pillar
3. Planner: sets intentions for next week
4. Critic: scores the plan, suggests improvements
5. Loop: refines until the critic is satisfied (max 2 rounds)

Input: `week_data.json` — structured week summary (or just journal entries as text)
Output: `weekly_review_YYYY-WNN.md`
