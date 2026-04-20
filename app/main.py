import os
import httpx
from fastapi import FastAPI
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from typing import List, Dict


app = FastAPI()
history_store: Dict[str, List] = {}

LITELLM_URL = os.getenv("LITELLM_URL", "http://litellm:4000/v1")
DOCS_PATH = "/app/data"
TARGET_MODEL = "local-model"  # или другая ваша модель

def load_all_knowledge():
    """Загружает все текстовые файлы из папки и объединяет их в одну строку."""
    knowledge = ""
    if os.path.exists(DOCS_PATH):
        for filename in os.listdir(DOCS_PATH):
            if filename.endswith(".txt"):
                with open(os.path.join(DOCS_PATH, filename), 'r', encoding='utf-8') as f:
                    knowledge += f"\n--- Файл: {filename} ---\n"
                    knowledge += f.read() + "\n"
    return knowledge

class ChatRequest(BaseModel):
    prompt: str
    session_id: str


KNOWLEDGE_BASE = load_all_knowledge()

@app.post("/chat")
async def ask_rag(chat_request: ChatRequest):
    sid = chat_request.session_id
    
    try:
        http_client = httpx.Client()
        llm = ChatOpenAI(
            model=TARGET_MODEL,
            openai_api_key="nothing",  # Ключ не нужен, так как мы перенаправляем запрос на локальный сервер
            openai_api_base=LITELLM_URL,
            http_client=http_client, # Для того чтобы обходить впн
            max_retries=0
        )

        if sid not in history_store:
            history_store[sid] = []
        
        if len(history_store[sid]) > 5:
            history_store[sid] = history_store[sid][-5:]

        messages = [
            SystemMessage(content=f"""Ты чат-бот, который консультирует пользователей по правилам международной стажировки.
            Ты должен отвечать на вопросы, используя только информацию из предоставленного контекста. Если ответа нет в контексте,
            задай уточняющий вопрос, чтобы понять, что именно интересует пользователя. 
            Учти, что у пользователя нет доступа к контексту.
            Не придумывай информацию, которой нет в контексте.
            КОНТЕКСТ:
            {KNOWLEDGE_BASE}"""),
            *history_store[sid],
            HumanMessage(content=chat_request.prompt)
        ]

        response = llm.invoke(messages)
        history_store[sid].append(HumanMessage(content=chat_request.prompt))
        history_store[sid].append(AIMessage(content=response.content))

        return {
            "answer": response.content,
        }
        
    except Exception as e:
        return {"answer": f"Ошибка: {str(e)}"}
