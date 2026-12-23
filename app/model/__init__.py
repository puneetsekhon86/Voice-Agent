# from google import genai
# from app.config import settings

# client = genai.Client(api_key=settings.GEMINI_API_KEY)

# stream = client.interactions.create(
#     model=settings.GEMINI_MODEL,
#     input="Explain how AI works",
#     stream=True,
#     timeout=settings.REQUEST_TIMEOUT_SECONDS
# )
# for event in stream:
#     print(event, flush=True)