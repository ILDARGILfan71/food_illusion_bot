import os
from dotenv import load_dotenv
load_dotenv()
token = os.getenv("HELPER_BOT_TOKEN")
print(f"Токен прочитан из .env: '{token}'")
print(f"Длина токена: {len(token) if token else 0}")
