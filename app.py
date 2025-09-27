import os
from typing import List
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI

app = FastAPI()

# Ключи из окружения
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
CURRENTS_API_KEY = os.getenv("CURRENTS_API_KEY")  # опционально

if not OPENAI_API_KEY:
    raise RuntimeError("Переменная окружения OPENAI_API_KEY не установлена.")

client = OpenAI(api_key=OPENAI_API_KEY)

class Topic(BaseModel):
    topic: str

async def get_recent_news(topic: str) -> List[str]:
    """До 5 заголовков или пустой список, если нет ключа/ошибка."""
    if not CURRENTS_API_KEY:
        return []
    url = "https://api.currentsapi.services/v1/latest-news"
    params = {"language": "en", "keywords": topic, "apiKey": CURRENTS_API_KEY}
    try:
        async with httpx.AsyncClient(timeout=10) as ac:
            r = await ac.get(url, params=params)
        r.raise_for_status()
        news = r.json().get("news", [])[:5]
        return [n.get("title", "").strip() for n in news if n.get("title")]
    except Exception:
        return []

def _gen(sys: str, user: str, max_tokens: int = 400, temperature: float = 0.7) -> str:
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": sys},
            {"role": "user", "content": user},
        ],
        max_tokens=max_tokens,
        temperature=temperature,
    )
    return resp.choices[0].message.content.strip()

async def generate_content(topic: str) -> dict:
    news_list = await get_recent_news(topic)
    news_block = "\n".join([f"- {t}" for t in news_list]) if news_list else "нет свежих заголовков"

    title = _gen(
        "Ты редактор заголовков.",
        f"Придумай цепляющий, точный заголовок для статьи по теме «{topic}». "
        f"Учитывай свежие новости (если есть):\n{news_block}\n"
        "Коротко, без кавычек, до 12 слов.",
        max_tokens=60, temperature=0.5
    )

    meta = _gen(
        "Ты SEO-копирайтер.",
        f"Напиши информативное мета-описание к статье «{title}» (140–160 символов), "
        "естественно включи главное ключевое слово из темы.",
        max_tokens=120, temperature=0.5
    )

    post = _gen(
        "Ты помощник-копирайтер для Telegram-канала.",
        f"""Напиши подробный пост по теме «{topic}». Используй свежие новости (если есть):
{news_block}

Требования:
1) 8–12 абзацев, 3–4 предложения в абзаце;
2) чёткие подзаголовки (H2/H3 в plain text);
3) вводная, основная часть, вывод;
4) лёгкий, деловой тон; без эмодзи;
5) добавь 2–3 практических совета.
""",
        max_tokens=1000, temperature=0.7
    )

    return {"title": title, "meta_description": meta, "post_content": post}

@app.post("/generate-post")
async def generate_post_api(payload: Topic):
    try:
        return await generate_content(payload.topic)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {e}")

@app.get("/")
async def root():
    return {"message": "Service is running"}

@app.get("/heartbeat")
async def heartbeat():
    return {"status": "OK"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port)
