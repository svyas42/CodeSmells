# OpenAI API key — setup and restrictions

Needed by: Person B (repeated/paraphrased classification queries), Person D (self-critique
re-check calls). Set this up once, share access to the budget/dashboard, not the raw key.

## 1. Create a dedicated Project, not a personal key

On platform.openai.com, create a **Project** named something like `tai4se-codecureagent`,
separate from any personal/default project. Create the API key *inside* that project.
This keeps usage, billing, and revocation scoped to the course project only.

## 2. Hard spending limit, not just an alert

Under that project's Billing → Limits, set a **hard budget limit**, not merely an email
alert. Based on the master doc's cost table:

| Phase | Est. cost |
|---|---|
| Pilot (10–20 warnings × 5 repeats, classification-only) | ~$1 |
| B: self-consistency on 11 hallucination + 22 controls × 5 repeats + 2 paraphrases | ~$2–3 |
| D: self-critique re-check on the same 33 (1 extra call each) | <$1 |
| Buffer for mistakes / reruns | ~$5 |

**Set the hard limit at $15–20** for this two-week phase. Raise it later with the team's
sign-off, not silently.

Also set email alerts at $5 and $10 so you notice before hitting the cap.

## 3. Restrict the key's permissions

When creating the key, choose **Restricted key** (not "All" / full access). Grant only:

- **Model capabilities: Write** (required for chat completions — this is the only endpoint
  the codebase calls: `openai.ChatCompletion.create` in
  `code_cure_agent/agent_core/llm/providers/openai.py`).

Explicitly leave disabled: Assistants, Fine-tuning, Images, Audio/Realtime, Files, Vector
stores/Threads, Admin, Billing. Nothing in this repo touches those endpoints.

## 4. Model

The paper and this repo default to `gpt-4.1-mini-2025-04-14`
(`code_cure_agent/run_on_dataset.sh`). Do not switch models mid-experiment — cost and
behavior comparisons assume the same model throughout. If the dashboard offers model
allow-listing on the key, lock it to that one model.

## 5. Expiration

Set the key to expire in ~2–3 weeks (matching this sprint). Rotate rather than reuse past
that point — cheap insurance if it ever leaks into a screenshot or shared terminal.

## 6. Never commit it

`code_cure_agent/set_api_key.py` writes the key in **plaintext** to `code_cure_agent/.env`
and `.env` at the repo root. Both paths are now in `.gitignore`. Before running
`set_api_key.py`, confirm with `git status` that neither `.env` file shows as trackable.

Do not paste the key into Slack/Discord/chat. If sharing is needed, use the project
dashboard's member invite instead of sharing the key string.

## 7. Where it gets used

- `code_cure_agent/set_api_key.py` — interactive prompt, writes `.env`.
- `agent_core/__init__.py` — loads `.env` via `python-dotenv` at import time.
- `agent_core/llm/providers/openai.py` — the only place `openai.ChatCompletion.create` is
  called from inside the agent.
- `team_shared/self_validation/self_critique.py` (this sprint's new script) — reads
  `OPENAI_API_KEY` from the environment directly; falls back to a no-cost dry-run mode if
  unset.
