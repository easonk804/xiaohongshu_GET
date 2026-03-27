"""对话交互路由"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uuid
import asyncio
import logging
import traceback

from ..websocket import manager, ProgressMessage, TaskStatus

logger = logging.getLogger(__name__)
from src.agent.intent_recognizer import IntentRecognizer
from src.agent.task_scheduler import TaskScheduler
from src.agent.result_formatter import ResultFormatter
from src.llm.client import LLMClient

router = APIRouter(prefix="/chat", tags=["chat"])

# 初始化组件
llm_client = LLMClient()
intent_recognizer = IntentRecognizer(llm_client)
task_scheduler = TaskScheduler()
result_formatter = ResultFormatter()


class ChatMessage(BaseModel):
    """聊天消息"""
    message: str
    client_id: Optional[str] = None


class IntentResult(BaseModel):
    """意图识别结果"""
    intent: str
    params: Dict[str, Any]
    confidence: float


@router.post("/message")
async def send_message(chat: ChatMessage):
    """发送消息（HTTP 方式，用于简单测试）"""
    # TODO: 集成 LLM 意图识别
    # 这里是模拟响应
    return {
        "status": "received",
        "message": chat.message,
        "client_id": chat.client_id or str(uuid.uuid4())
    }


@router.websocket("/ws/{client_id}")
async def websocket_chat(websocket: WebSocket, client_id: str):
    """WebSocket 对话接口"""
    await manager.connect(client_id, websocket)
    
    try:
        # 发送欢迎消息
        await manager.send_progress(
            client_id,
            ProgressMessage(
                status=TaskStatus.IDLE,
                message="已连接，请输入您的需求"
            )
        )
        
        while True:
            # 接收用户消息
            data = await websocket.receive_text()
            
            # 发送意图识别状态
            await manager.send_progress(
                client_id,
                ProgressMessage(
                    status=TaskStatus.INTENT_RECOGNIZING,
                    message="正在理解您的需求..."
                )
            )
            
            # 实际调用 LLM 意图识别
            intent_result = await intent_recognizer.recognize(data)
            
            if intent_result.intent == "invalid" or intent_result.error:
                await manager.send_progress(
                    client_id,
                    ProgressMessage(
                        status=TaskStatus.FAILED,
                        message="无法理解您的需求",
                        error=intent_result.error or "请提供更明确的指令，例如：\n"
                              "• 帮我看看这个帖子：https://xhslink.com/xxx\n"
                              "• 搜索 美妆 教程\n"
                              "• 看看这个博主：https://www.xiaohongshu.com/user/profile/xxx"
                    )
                )
                continue
            
            # 设置状态回调
            async def status_callback(status, message):
                await manager.send_progress(
                    client_id,
                    ProgressMessage(status=TaskStatus(status), message=message)
                )
            
            task_scheduler.set_status_callback(status_callback)
            
            # 实际调用浏览器执行器
            try:
                result = await task_scheduler.execute(
                    intent_result.intent,
                    intent_result.params.model_dump() if hasattr(intent_result.params, 'model_dump') else {}
                )
            except Exception as e:
                logger.error(f"Task execution failed: {e}\n{traceback.format_exc()}")
                await manager.send_progress(
                    client_id,
                    ProgressMessage(
                        status=TaskStatus.FAILED,
                        message=f"执行失败: {str(e)}",
                        error=traceback.format_exc()
                    )
                )
                continue
            
            # 格式化结果
            formatted_result = result_formatter.format(result, intent_result.intent)
            
            # 发送完成状态
            await manager.send_progress(
                client_id,
                ProgressMessage(
                    status=TaskStatus.COMPLETED,
                    message="完成",
                    data={"result": result, "formatted": formatted_result}
                )
            )
    
    except WebSocketDisconnect:
        manager.disconnect(client_id)
