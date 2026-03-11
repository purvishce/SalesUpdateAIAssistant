---
title: SalesUpdateAIAssistant
emoji: 🐠
colorFrom: green
colorTo: gray
sdk: gradio
sdk_version: 6.9.0
app_file: app.py
pinned: false
license: mit
short_description: Sales Update AI Assistant
---

# Sales Update Assistant

Sales Update Assistant is a Gradio-powered workflow that keeps sales leaders aligned on progress, risks, and next actions by turning raw narratives into an interactive chat experience. This repository powers the Hugging Face Space `SalesUpdateAIAssistant`; it is pushed directly from here to Hugging Face Spaces so the exact UI and logic you work on locally become the live Space.

## Highlights

- **Guided composer** lets an operator select a salesperson, paste the latest narrative, and save it into the SQLite-backed `sales_updates.db` history store.
- **AI Gap Analysis** compares the current entry with the last saved update via `summarizer.gap_analysis`, surfacing missing or unclear items without leaving the chat thread.
- **Historical lookup** uses a configurable date range (defaulting to 90 days) and returns previous updates as structured HTML cards.
- **Polished UI** with bespoke CSS keeps the chat log, action buttons, and response cards consistent with the experience on the Hugging Face Space.

## Architecture & key files

- `app.py` defines the Gradio Blocks layout, inlined CSS, button handlers (`handle_submit`, `handle_gap`, `handle_previous`), and the chat renderer.
- `db.py` is a thin SQLite wrapper that creates the `updates` table, saves sales updates, and streams history for dropdown suggestions and query results.
- `summarizer.py` crafts prompts for `gpt-4.1-nano` through the OpenAI Python client; it returns structured HTML for gap analysis and can stream manager summaries if needed.
- `key_security.py` and `encrypt_key.py` support both plain and encrypted OpenAI keys so the Hugging Face Space can keep secrets out of the repo while still accessing them through `APP_MASTER_KEY`.

## Local setup

1. Install dependencies: `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and populate secrets.
   - For development: set `OPENAI_API_KEY`.
   - For production/Hugging Face: use `APP_MASTER_KEY` plus `OPENAI_API_KEY_ENC`. Run `python encrypt_key.py` once after setting `OPENAI_API_KEY` and `APP_MASTER_KEY` to generate the encrypted token.
3. Launch locally with `python app.py`. Gradio will expose the interface you will later push to the Hugging Face Space.
4. The Space reuses the same environment helpers so you can `git push` this repo and the deployed app will honor the encrypted key configuration.

## Operational notes

- The SQLite file `sales_updates.db` lives in the repo root so updates persist between restarts. Back it up before major refactors.
- Gap analysis pairs the newest submitted text with `get_last_update`; the HTML result is rendered and styled inside the chat frame (`response-card`, `response-section`, etc.).
- The action status line keeps operators aware of the currently selected workflow (`Submit Update`, `Gap Analysis`, or `View Previous`).
- Date-range inputs default to the last 90 days but can extend further for long-term retrospectives.

## Screenshots

1. **Fresh session** — the chat board loads with the gradient theme, the dropdown/date controls, and the three action buttons before any submissions.
   ![Fresh session](Screenshot%202026-03-10%20205731.png)
   This view shows the initial greeting card, the composer for update text, and the default date ranges before an operator selects an action.
2. **Gap Analysis response** — after submitting new copy, the assistant compares it to the previous update and returns the `Gap Analysis` card with executive-friendly sections.
   ![Gap analysis](Screenshot%202026-03-10%20205947.png)
   The card surfaces the meta tag, missing items, and immediate actions without overwriting prior history in the chat.
3. **History lookup** — `View Previous` fetches prior notes and displays them as per-date sections so leadership can trace what was already communicated.
   ![History lookup](Screenshot%202026-03-10%20210047.png)
   Each section retains the original paragraphs saved in SQLite, helping snapshot comparisons.

## Additional resources

- Hugging Face Spaces configuration guide: https://huggingface.co/docs/hub/spaces-config-reference
