import asyncio
from src.agent.intent_recognizer import IntentRecognizer
from src.llm.client import LLMClient

async def test():
    client = LLMClient()
    recognizer = IntentRecognizer(client)
    
    # 测试简单搜索
    result = await recognizer.recognize('教学物理的博主')
    print(f'简单搜索: Intent={result.intent}, keyword={result.params.keyword}')
    
    # 测试博主分析
    result2 = await recognizer.recognize('筛选出物理教学领域流量好的博主，分析为什么流量好')
    print(f'博主分析: Intent={result2.intent}, keyword={result2.params.keyword}')

asyncio.run(test())
