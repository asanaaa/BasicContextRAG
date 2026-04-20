import requests
import os

os.environ['NO_PROXY'] = 'localhost,127.0.0.1'

url = "http://localhost:8000/chat"
data = {"prompt": "Ваш вопрос?", "session_id": "your_session_id"} # Сюда напишите ваш вопрос

try:
    response = requests.post(url, json=data)
    print(response.json()["answer"])

except Exception as e:
    print(f"Ошибка: {e}")