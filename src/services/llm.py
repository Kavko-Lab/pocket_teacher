import os
import httpx
from openai import AsyncOpenAI
from dotenv import load_dotenv


load_dotenv()

# init client OpenAI Ollama
client = AsyncOpenAI(
    base_url="http://127.0.0.1:11434/v1",
    api_key="ollama",
    http_client=httpx.AsyncClient(trust_env=False)
)

async def ask_ai_mentor(user_question: str, context_notes: list[str]) -> str:
    """
    Отправляет вопрос пользователя и конспекты в локальную Ollama,
    чтобы получить ответ от AI-наставника.
    """
    joined_notes = "\n\n---\n\n".join(context_notes) if context_notes else "У пользователя пока нет сохраненных конспектов."

    system_prompt = (
        "You are an intelligent AI mentor and study assistant. "
        "Your task is to help the user understand the material, answer questions, "
        "explain complex concepts, and conduct mini-quizzes. "
        "Use the user's saved notes as your primary source of knowledge. "
        "If the answer is not in the notes, rely on your general knowledge, but emphasize the user's materials. "
        "Always respond in the same language the user uses in their message.\n\n"
        f"Here are the user's notes:\n{joined_notes}"
    )

    try:
        response = await client.chat.completions.create(
            model="llama3",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_question}
            ],
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"Ollama API Error: {e}")
        return "⚠️ Не удалось связаться с локальной моделью Ollama. Убедись, что приложение запущено."
    