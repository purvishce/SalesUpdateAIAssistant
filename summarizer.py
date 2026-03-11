from openai import OpenAI

from key_security import get_openai_api_key


def _get_client():
    return OpenAI(api_key=get_openai_api_key())


def summarize(previous, current):
    prompt = f"""
You are a sales operations analyst at an asset management firm.

Compare the previous update and current update.

Previous Update:
{previous}

Current Update:
{current}

Return only clean HTML inside a single wrapping <section class="executive-card">.
Make it concise, executive-friendly, and easy to paste into an HTML page.

Required structure:
- <div class="executive-meta">Change Summary</div>
- <h3>Executive Summary</h3>
- One short <p> with the most important takeaway
- <h4>Key Changes</h4> with a short <ul>
- <h4>Risks or Missing Updates</h4> with a short <ul>
- <h4>Required Follow-Up</h4> with a short <ul>

Rules:
- Be specific and insight-focused.
- Use plain business language.
- Do not use Markdown.
- Do not add code fences.
- If data is missing, say that directly in the bullet.
"""
    return _complete_prompt(prompt)


def gap_analysis(previous, current):
    prompt = f"""
You are a sales operations analyst at an asset management firm.

Compare the previous update and current update to identify missing information.

Previous Update:
{previous}

Current Update:
{current}

Return only clean HTML inside a single wrapping <section class="executive-card">.
Make it concise, executive-friendly, and HTML-friendly.

Required structure:
- <div class="executive-meta">Gap Analysis</div>
- <h3>Key Gaps</h3>
- One short <p> describing the overall situation
- <h4>Missing or Unclear Items</h4> with a short <ul>
- <h4>Immediate Actions</h4> with a short <ul>

Rules:
- Include only actual gaps found in the two updates.
- No generic coaching.
- No Markdown.
- No code fences.
- Mention owner or timing only when stated or strongly implied.
"""
    return _complete_prompt(prompt)


def summarize_manager_updates(name, updates):
    prompt = f"""
You are a sales operations analyst summarizing updates for managers.

Salesperson: {name}

Updates:
{updates}

Return only clean HTML inside a single wrapping <section class="executive-card">.
The result must be concise, executive-friendly, and ready to render in an HTML container.

Required structure:
- <div class="executive-meta">Manager Summary</div>
- <h3>Executive Summary</h3>
- One short <p> with the top insight
- <h4>Wins and Pipeline Movement</h4> with a short <ul>
- <h4>Risks and Gaps</h4> with a short <ul>
- <h4>Recommended Actions</h4> with a short <ul>

Rules:
- Focus on decision-useful information.
- Be direct and specific.
- No Markdown.
- No code fences.
- Do not include a disclaimer.
"""
    return _complete_prompt(prompt)


def summarize_manager_updates_stream(name, updates):
    prompt = f"""
You are a sales operations analyst summarizing updates for managers.

Salesperson: {name}

Updates:
{updates}

Return only clean HTML inside a single wrapping <section class="executive-card">.
The result must be concise, executive-friendly, and ready to render in an HTML container.

Required structure:
- <div class="executive-meta">Manager Summary</div>
- <h3>Executive Summary</h3>
- One short <p> with the top insight
- <h4>Wins and Pipeline Movement</h4> with a short <ul>
- <h4>Risks and Gaps</h4> with a short <ul>
- <h4>Recommended Actions</h4> with a short <ul>

Rules:
- Focus on decision-useful information.
- Be direct and specific.
- No Markdown.
- No code fences.
- Do not include a disclaimer.
"""

    try:
        client = _get_client()
        response = client.chat.completions.create(
            model="gpt-4.1-nano",
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )

        full_text = ""
        for chunk in response:
            if chunk.choices[0].delta.content:
                full_text += chunk.choices[0].delta.content
                yield full_text
    except Exception as e:
        yield (
            '<section class="executive-card executive-empty">'
            "<h3>Configuration error</h3>"
            f"<p>{e}</p>"
            "</section>"
        )


def _complete_prompt(prompt):
    try:
        client = _get_client()
        response = client.chat.completions.create(
            model="gpt-4.1-nano",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        return (
            '<section class="executive-card executive-empty">'
            "<h3>Configuration error</h3>"
            f"<p>{e}</p>"
            "</section>"
        )
