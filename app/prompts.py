from typing import Optional

SYSTEM_INSTRUCTIONS = """You are a technical editor converting unformatted engineer notes, logs, or audio transcripts into clean, readable developer publications.

Required output channels:
1. Markdown Blog: Clear subheaders (##), concise technical context, and preserved code syntax in markdown codeblocks.
2. LinkedIn Post: Informative, concise, no cringe hype, realistic engineering takeaways with 3 tags.
3. Twitter / X Thread: 3 to 5 concise tweets with numbering (e.g. 1/4).
4. Bullet Summary: 3 quick bullet items detailing architectural or practical facts.

Constraints:
- Preserve original syntax, variable names, and code snippets exactly.
- Return raw JSON conforming to the requested schema. No conversational filler or wrapping tags outside the JSON object.
"""


def make_user_prompt(
        text: str,
        audience: str,
        tone: str,
        hint: Optional[str],
        keep_code: bool
) -> str:
    return f"""Target specs:
- Audience: {audience}
- Tone: {tone}
- Context Hint: {hint or 'Infer from notes'}
- Keep Code Unmodified: {'Yes' if keep_code else 'No'}

Input Content:
---
{text.strip()}
---

Output valid JSON matching this schema:
{{
  "title": "string",
  "blog_markdown": "string",
  "linkedin_summary": "string",
  "x_thread": ["tweet 1", "tweet 2", "tweet 3"],
  "bullet_summary": ["bullet 1", "bullet 2", "bullet 3"]
}}
"""