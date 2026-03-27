import asyncio
from src.llm.client import LLMClient

async def test():
    client = LLMClient()
    try:
        response, provider = await client.chat([
            {'role': 'system', 'content': '你是一个助手，只返回JSON'},
            {'role': 'user', 'content': '返回 {"test": "ok"}'}
        ])
        print(f'Response: {response}')
        print(f'Provider: {provider}')
    except Exception as e:
        print(f'Error: {e}')
        import traceback
        traceback.print_exc()

asyncio.run(test())
