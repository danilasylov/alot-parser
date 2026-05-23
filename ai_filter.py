import asyncio
import json
import re
import anthropic

from config import ANTHROPIC_API_KEY, CLAUDE_MODEL

_semaphore = asyncio.Semaphore(3)

SYSTEM_PROMPT = """Ты эксперт по оценке фриланс-задач с точки зрения выполнимости AI-агентом (например, Claude Code).
Всегда отвечай ТОЛЬКО валидным JSON без markdown-обёртки."""

USER_PROMPT_TEMPLATE = """Оцени этот фриланс-проект:

Название: {title}
Описание: {description}
Категория: {category}
Цена: {price}

Ответь JSON строго в этом формате:
{{
  "can_ai_complete": true или false,
  "complexity": "easy" или "medium" или "hard",
  "reason": "одно предложение по-русски до 100 символов — почему такая оценка",
  "what_to_do": "список шагов что нужно сделать, 3-5 пунктов через \\n",
  "how_ai_helps": "2-4 предложения — как конкретно Claude/AI-агент выполнит задачу"
}}

Критерии:
- can_ai_complete: true если AI-агент может автономно выполнить задачу без специальных физических действий или закрытого контекста
- easy: рутинная автоматизация, стандартные API-интеграции, простые скрипты (~1-3 часа)
- medium: многошаговая логика, умеренные знания домена, боты с БД, парсеры (~4-12 часов)
- hard: сложная архитектура, узкоспециализированная экспертиза, интеграции с legacy системами"""


def _format_price(project: dict) -> str:
    pf = project.get("price_from")
    pt = project.get("price_to")
    cur = project.get("price_currency", "₽")
    if pf and pt:
        return f"{pf:,} — {pt:,} {cur}"
    elif pf:
        return f"от {pf:,} {cur}"
    elif pt:
        return f"до {pt:,} {cur}"
    return "не указана"


async def evaluate_project(project: dict) -> dict:
    client = anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

    prompt = USER_PROMPT_TEMPLATE.format(
        title=project.get("title", "")[:200],
        description=project.get("description", "")[:600],
        category=project.get("category", ""),
        price=_format_price(project),
    )

    for attempt in range(3):
        try:
            async with _semaphore:
                response = await client.messages.create(
                    model=CLAUDE_MODEL,
                    max_tokens=600,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": prompt}],
                    timeout=40.0,
                )
            raw = response.content[0].text.strip()
            # Strip possible markdown code fences
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            evaluation = json.loads(raw)
            project["ai_evaluation"] = evaluation
            return project
        except anthropic.RateLimitError:
            wait = 2 ** attempt
            print(f"[AI] Rate limit, жду {wait}с...")
            await asyncio.sleep(wait)
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            print(f"[AI] Ошибка парсинга ответа: {e}")
            break
        except Exception as e:
            print(f"[AI] Ошибка: {e}")
            if attempt == 2:
                break
            await asyncio.sleep(1)

    # Fallback evaluation
    project["ai_evaluation"] = {
        "can_ai_complete": None,
        "complexity": "unknown",
        "reason": "Не удалось получить оценку",
        "what_to_do": "Анализ недоступен",
        "how_ai_helps": "Анализ недоступен",
    }
    return project


async def evaluate_projects_batch(projects: list) -> list:
    tasks = [evaluate_project(p) for p in projects]
    return await asyncio.gather(*tasks)
