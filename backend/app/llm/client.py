from openai import AsyncOpenAI
from app.config.settings import settings

class LLMClient:
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_API_BASE_URL)

    async def generate_response(self, query: str, context: str) -> str:
        # For now, we will just return a dummy response.
        # In a real implementation, we would use the OpenAI API to generate a response.
        # response = await self.client.chat.completions.create(
        #     model=settings.LLM_MODEL,
        #     messages=[
        #         {"role": "system", "content": "You are a helpful assistant."},
        #         {"role": "user", "content": f"Context: {context}\n\nQuestion: {query}"}
        #     ],
        #     max_tokens=settings.LLM_MAX_TOKENS,
        #     temperature=settings.LLM_TEMPERATURE,
        # )
        # return response.choices[0].message.content
        return "This is a dummy response from the LLM."
