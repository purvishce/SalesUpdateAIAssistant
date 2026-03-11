import html
import re
from datetime import date, timedelta

import gradio as gr

from db import get_all_previous_updates, get_last_update, init_db, list_salespeople, save_update
from summarizer import gap_analysis

init_db()

APP_CSS = """
body, .gradio-container {
    background:
        radial-gradient(circle at top, rgba(31, 82, 180, 0.14), transparent 32%),
        linear-gradient(180deg, #020817 0%, #04122d 52%, #030b1d 100%);
    color: #e5eefc;
    font-family: "Segoe UI", Tahoma, sans-serif;
}
.page-title {
    text-align: center;
    color: #f8fbff;
    font-size: 2rem;
    font-weight: 700;
    margin: 8px 0 18px;
}
.chat-frame {
    border: 1px solid rgba(142, 166, 210, 0.24);
    border-radius: 16px;
    background: linear-gradient(180deg, rgba(6, 18, 45, 0.92), rgba(4, 12, 30, 0.96));
    min-height: 520px;
    max-height: 520px;
    padding: 16px;
    overflow-y: auto;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.03), 0 18px 40px rgba(0,0,0,0.28);
}
.chat-tag {
    display: inline-block;
    font-size: 12px;
    color: #c4d4f5;
    border: 1px solid rgba(152, 171, 212, 0.28);
    border-radius: 8px;
    padding: 4px 8px;
    margin-bottom: 18px;
}
.chat-thread {
    display: flex;
    flex-direction: column;
    gap: 14px;
}
.msg-row {
    display: flex;
}
.msg-row.user {
    justify-content: flex-end;
}
.msg-row.assistant {
    justify-content: flex-start;
}
.msg-bubble {
    max-width: 82%;
    padding: 12px 14px;
    border-radius: 16px;
    line-height: 1.5;
    font-size: 14px;
}
.msg-row.user .msg-bubble {
    background: linear-gradient(180deg, rgba(92, 103, 125, 0.95), rgba(72, 81, 101, 0.95));
    color: #f5f7fb;
}
.msg-row.assistant .msg-bubble {
    color: #d9e7ff;
    background: rgba(9, 20, 46, 0.78);
    border: 1px solid rgba(125, 151, 202, 0.18);
}
.msg-bubble h3, .msg-bubble h4 {
    color: #f1f6ff;
    margin: 0 0 8px;
}
.msg-bubble p {
    margin: 0 0 8px;
}
.msg-bubble ul {
    margin: 0;
    padding-left: 18px;
}
.msg-bubble li {
    margin-bottom: 6px;
}
.action-note {
    color: #96acd4;
    font-size: 13px;
}
.control-strip {
    margin: 14px 0 10px;
}
.control-note {
    color: #9fb6dc;
    font-size: 12px;
}
.composer-row {
    align-items: stretch;
    gap: 10px;
}
.submit-col {
    max-width: 120px;
    min-width: 90px;
}
.rich-copy {
    font-family: Georgia, "Times New Roman", serif;
}
.rich-copy p,
.rich-copy li {
    font-size: 15px;
}
.rich-copy strong {
    color: #f8fbff;
}
.request-card {
    background: rgba(84, 101, 132, 0.24);
    border: 1px solid rgba(156, 176, 214, 0.18);
    border-radius: 14px;
    padding: 10px 12px;
}
.response-card {
    background: linear-gradient(180deg, rgba(13, 28, 63, 0.92), rgba(9, 18, 40, 0.96));
    border: 1px solid rgba(130, 158, 214, 0.2);
    border-radius: 14px;
    padding: 14px 16px;
}
.response-meta {
    display: inline-block;
    color: #9bb4de;
    font-size: 11px;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-bottom: 10px;
}
.response-summary {
    color: #b8c9e8;
    font-size: 13px;
    margin-bottom: 12px;
}
.response-section {
    margin-top: 14px;
    padding-top: 12px;
    border-top: 1px solid rgba(143, 166, 209, 0.14);
}
.response-section:first-of-type {
    margin-top: 0;
    padding-top: 0;
    border-top: 0;
}
.response-empty {
    background: linear-gradient(180deg, rgba(46, 18, 26, 0.9), rgba(25, 10, 18, 0.95));
    border-color: rgba(220, 113, 138, 0.24);
}
"""


def _default_range(days=90):
    end_date = date.today()
    start_date = end_date - timedelta(days=days)
    return start_date.isoformat(), end_date.isoformat()


def _render_message(role, content_html):
    return (
        f'<div class="msg-row {role}">'
        f'<div class="msg-bubble">{content_html}</div>'
        f"</div>"
    )


def _render_chat(history):
    if not history:
        history = [_render_message("assistant", _welcome_html())]
    return (
        '<div class="chat-frame">'
        '<div class="chat-tag">Chatbot</div>'
        f'<div class="chat-thread">{"".join(history)}</div>'
        "</div>"
    )


def _welcome_html():
    return (
        "<h3>Greetings.</h3>"
        "<p>What do you want to do?</p>"
        "<p class='action-note'>Choose one of the three buttons below.</p>"
    )


def _append(history, role, content_html):
    next_history = list(history or [])
    next_history.append(_render_message(role, content_html))
    return next_history


def _safe_paragraphs(text):
    blocks = [segment.strip() for segment in (text or "").split("\n") if segment.strip()]
    if not blocks:
        return "<p>No content available.</p>"
    return "".join(f"<p>{html.escape(block)}</p>" for block in blocks)


def _response_card(title, body_html, meta=None, summary=None, empty=False):
    classes = "response-card response-empty" if empty else "response-card"
    meta_html = f'<div class="response-meta">{html.escape(meta)}</div>' if meta else ""
    summary_html = f'<div class="response-summary">{html.escape(summary)}</div>' if summary else ""
    return f'<div class="{classes} rich-copy">{meta_html}<h3>{html.escape(title)}</h3>{summary_html}{body_html}</div>'


def _response_section(title, body_html):
    return f'<div class="response-section"><h4>{html.escape(title)}</h4>{body_html}</div>'


def _looks_like_html(text):
    lowered = (text or "").lower()
    return "<section" in lowered or "<div" in lowered or "<p" in lowered or "<ul" in lowered


def _strip_formatting_prefix(text):
    return re.sub(r"^\s*(#{1,6}|\*+|-+|\d+[.)])\s*", "", text).strip()


def _markdown_to_html(text, title):
    lines = [line.rstrip() for line in (text or "").replace("\r\n", "\n").split("\n")]
    body = []
    bullets = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("```"):
            continue
        if line.startswith("- ") or line.startswith("* "):
            bullets.append(_strip_formatting_prefix(line))
            continue
        if bullets:
            items = "".join(f"<li>{html.escape(item)}</li>" for item in bullets)
            body.append(f"<ul>{items}</ul>")
            bullets = []
        if line.startswith("#"):
            body.append(f"<h4>{html.escape(_strip_formatting_prefix(line))}</h4>")
        else:
            body.append(f"<p>{html.escape(_strip_formatting_prefix(line))}</p>")
    if bullets:
        items = "".join(f"<li>{html.escape(item)}</li>" for item in bullets)
        body.append(f"<ul>{items}</ul>")
    return _response_card(title, "".join(body), meta="Analysis")


def _normalize_html(text, title):
    if _looks_like_html(text):
        return text
    return _markdown_to_html(text, title)


def _parse_date_range(start_text, end_text):
    try:
        start_date = date.fromisoformat((start_text or "").strip())
        end_date = date.fromisoformat((end_text or "").strip())
    except ValueError:
        return None, _response_card("Invalid date range", "<p>Use YYYY-MM-DD for Start Date and End Date.</p>", meta="Validation", empty=True)

    if start_date > end_date:
        return None, _response_card("Invalid date range", "<p>Start Date must be earlier than End Date.</p>", meta="Validation", empty=True)
    return (start_date, end_date), None


def _render_previous_updates(name, start_date, end_date):
    updates = get_all_previous_updates(name, limit=50)
    matches = []
    for raw_date, update_text in updates:
        try:
            update_date = date.fromisoformat(raw_date)
        except ValueError:
            continue
        if start_date <= update_date <= end_date:
            matches.append((update_date, update_text))

    if not matches:
        return _response_card(
            "Previous Updates",
            f"<p>No updates found for {html.escape(name)} between {start_date.isoformat()} and {end_date.isoformat()}.</p>",
            meta="History",
            empty=True
        )

    sections = []
    for update_date, update_text in matches:
        sections.append(_response_section(update_date.strftime('%b %d, %Y'), _safe_paragraphs(update_text)))
    return _response_card(
        "Previous Updates",
        "".join(sections),
        meta="History",
        summary=f"{name} | {start_date.isoformat()} to {end_date.isoformat()}"
    )


def _salesperson_update(selected_name=None):
    choices = list_salespeople()
    value = selected_name if selected_name else (choices[0] if choices else None)
    return gr.update(choices=choices, value=value)


def _request_summary(label, salesperson, start_date, end_date, include_update):
    parts = [f"<p><strong>Action:</strong> {html.escape(label)}</p>"]
    if salesperson:
        parts.append(f"<p><strong>Salesperson:</strong> {html.escape(salesperson)}</p>")
    if start_date or end_date:
        parts.append(f"<p><strong>Date Range:</strong> {html.escape(start_date)} to {html.escape(end_date)}</p>")
    if include_update:
        parts.append("<p><strong>Update:</strong> provided</p>")
    return f'<div class="request-card">{"".join(parts)}</div>'


def handle_submit(history, salesperson, update_text, start_date, end_date):
    clean_name = (salesperson or "").strip()
    clean_update = (update_text or "").strip()
    next_history = _append(history, "user", _request_summary("Submit Update", clean_name, start_date, end_date, bool(clean_update)))
    if not clean_name or not clean_update:
        response = _response_card("Submit Update", "<p>Select a salesperson and enter the update text first.</p>", meta="Action Required", empty=True)
    else:
        save_update(clean_name, str(date.today()), clean_update)
        response = _response_card("Update Saved", f"<p>Saved update for {html.escape(clean_name)}.</p>", meta="Completed", summary=date.today().isoformat())
    next_history = _append(next_history, "assistant", response)
    return _render_chat(next_history), next_history, "Selected action: Submit Update", _salesperson_update(clean_name), gr.update(value="")


def handle_gap(history, salesperson, update_text, start_date, end_date):
    clean_name = (salesperson or "").strip()
    clean_update = (update_text or "").strip()
    next_history = _append(history, "user", _request_summary("Gap Analysis", clean_name, start_date, end_date, bool(clean_update)))
    if not clean_name or not clean_update:
        response = _response_card("Gap Analysis", "<p>Select a salesperson and enter the current update text first.</p>", meta="Action Required", empty=True)
    else:
        previous = get_last_update(clean_name)
        if not previous:
            response = _response_card("Gap Analysis", f"<p>No previous update found for {html.escape(clean_name)}.</p>", meta="Not Available", empty=True)
        else:
            response = _normalize_html(gap_analysis(previous, clean_update), "Gap Analysis")
    next_history = _append(next_history, "assistant", response)
    return _render_chat(next_history), next_history, "Selected action: Gap Analysis", _salesperson_update(clean_name), gr.update(value="")


def handle_previous(history, salesperson, update_text, start_date, end_date):
    clean_name = (salesperson or "").strip()
    next_history = _append(history, "user", _request_summary("View Previous Updates", clean_name, start_date, end_date, False))
    if not clean_name:
        response = _response_card("Previous Updates", "<p>Select a salesperson first.</p>", meta="Action Required", empty=True)
    else:
        parsed_range, error = _parse_date_range(start_date, end_date)
        if error:
            response = error
        else:
            response = _render_previous_updates(clean_name, parsed_range[0], parsed_range[1])
    next_history = _append(next_history, "assistant", response)
    return _render_chat(next_history), next_history, "Selected action: View Previous Updates", _salesperson_update(clean_name)


initial_history = [_render_message("assistant", _welcome_html())]

with gr.Blocks(title="Sales Update Assistant", css=APP_CSS) as ui:
    chat_state = gr.State(initial_history)

    gr.Markdown("<div class='page-title'>Sales Update Assistant</div>")
    chat_view = gr.HTML(_render_chat(initial_history))

    with gr.Row(elem_classes=["control-strip"]):
        salesperson_input = gr.Dropdown(
            label="Salesperson",
            choices=list_salespeople(),
            allow_custom_value=True,
            interactive=True
        )
        start_date_input = gr.Textbox(label="Start Date", value=_default_range(90)[0], placeholder="YYYY-MM-DD")
        end_date_input = gr.Textbox(label="End Date", value=_default_range(90)[1], placeholder="YYYY-MM-DD")

    action_status = gr.Markdown("Selected action: none")

   
    with gr.Row(elem_classes=["composer-row"]):
        message_input = gr.Textbox(
            placeholder="Type or paste update text here...",
            lines=3,          # visible lines
            max_lines=6,      # after this → scrollbar appears
            show_label=False,
            scale=9
            )
        with gr.Column(scale=1, elem_classes=["submit-col"]):
            submit_btn = gr.Button("Submit Update", variant="primary")
            gap_btn = gr.Button("Gap Analysis")
            previous_btn = gr.Button("View Previous")

    #with gr.Row():
     #   gap_btn = gr.Button("Gap Analysis")
      #  previous_btn = gr.Button("View Previous")

    gr.Markdown("<div class='control-note'>Use the update box for Submit Update and Gap Analysis. Use the date range for View Previous.</div>")

    submit_btn.click(
        fn=handle_submit,
        inputs=[chat_state, salesperson_input, message_input, start_date_input, end_date_input],
        outputs=[chat_view, chat_state, action_status, salesperson_input, message_input],
        queue=False
    )
    gap_btn.click(
        fn=handle_gap,
        inputs=[chat_state, salesperson_input, message_input, start_date_input, end_date_input],
        outputs=[chat_view, chat_state, action_status, salesperson_input, message_input],
        queue=False
    )
    previous_btn.click(
        fn=handle_previous,
        inputs=[chat_state, salesperson_input, message_input, start_date_input, end_date_input],
        outputs=[chat_view, chat_state, action_status, salesperson_input],
        queue=False
    )
    ui.load(
        fn=lambda: _salesperson_update(),
        inputs=[],
        outputs=[salesperson_input]
    )

ui.launch()
