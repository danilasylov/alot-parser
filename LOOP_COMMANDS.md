
---

## STEP 2 — Run the parser

Run: `python3 /Users/danilasylov/Desktop/Gemini/Parser/alot_parser.py`

Parse JSON from stdout:
- If `status == "no_new_projects"` — do nothing.
- If `status == "new_projects"` — for each project:
  1. Evaluate (can_ai_complete, complexity, what_to_do, how_ai_helps)
  2. Send with buttons via:
     ```
     python3 /Users/danilasylov/Desktop/Gemini/Parser/tg_send.py 812507609 "<message_text>"
     ```
     Format (plain text, NO markdown * _ `):
     ```
     🆕 Новый проект | {category}

     📌 {title}
     🔗 {url}

     📝 {description, first 300 chars}

     💰 {price} | 🏷 {source_platform}

     🤖 AI-оценка: {✅ Да или ❌ Нет} | Сложность: {🟢 easy / 🟡 medium / 🔴 hard}
     💬 {reason, one sentence in Russian}

     📋 Что нужно сделать:
     {3-5 numbered steps in Russian}

     🧠 Как AI-агент это выполнит:
     {2-3 sentences in Russian}
     ```
  3. The script prints the message_id to stdout. Save to registry:
     - Read `/Users/danilasylov/Desktop/Gemini/Parser/message_registry.json`
     - Add `{ "<message_id>": <project_dict> }`
     - Write back
     - Also write project to `current_project.json`
  4. Wait 1 second between messages.
