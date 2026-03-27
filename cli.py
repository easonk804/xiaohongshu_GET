#!/usr/bin/env python
"""小红书智能浏览 Agent CLI"""

import asyncio
import sys
from src.agent.intent_recognizer import IntentRecognizer
from src.agent.task_scheduler import TaskScheduler
from src.agent.result_formatter import ResultFormatter
from src.llm.client import LLMClient


async def main():
    llm_client = LLMClient()
    intent_recognizer = IntentRecognizer(llm_client)
    task_scheduler = TaskScheduler()
    result_formatter = ResultFormatter()

    print("=" * 50)
    print("小红书智能浏览 Agent CLI")
    print("=" * 50)
    print("输入 'quit' 或 'exit' 退出")
    print("示例: 搜索 物理教学博主")
    print("=" * 50)

    while True:
        try:
            user_input = input("\n请输入需求: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in ('quit', 'exit', 'q'):
                print("正在关闭浏览器...")
                await task_scheduler.close()
                print("再见!")
                break

            print("\n正在识别意图...")
            intent_result = await intent_recognizer.recognize(user_input)

            if intent_result.intent == "invalid" or intent_result.error:
                print(f"无法理解: {intent_result.error or '请提供更明确的指令'}")
                continue

            print(f"意图: {intent_result.intent}")
            print(f"参数: {intent_result.params}")
            print("\n正在执行...")

            result = await task_scheduler.execute(
                intent_result.intent,
                intent_result.params.model_dump() if hasattr(intent_result.params, 'model_dump') else {}
            )

            formatted = result_formatter.format(result, intent_result.intent)
            print("\n" + "=" * 50)
            print(formatted)
            print("=" * 50)

        except KeyboardInterrupt:
            print("\n正在关闭...")
            await task_scheduler.close()
            break
        except Exception as e:
            print(f"错误: {e}")


if __name__ == "__main__":
    asyncio.run(main())
