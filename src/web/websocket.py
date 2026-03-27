"""WebSocket 进度推送模块"""
from fastapi import WebSocket
from typing import Dict, Optional
from enum import Enum
import json
import asyncio


class TaskStatus(str, Enum):
    """任务状态"""
    IDLE = "idle"
    INTENT_RECOGNIZING = "intent_recognizing"
    EXECUTING = "executing"
    EXTRACTING = "extracting"
    COMPLETED = "completed"
    FAILED = "failed"


class ProgressMessage:
    """进度消息"""
    
    def __init__(
        self,
        status: TaskStatus,
        message: str,
        data: Optional[Dict] = None,
        error: Optional[str] = None
    ):
        self.status = status
        self.message = message
        self.data = data or {}
        self.error = error
    
    def to_dict(self) -> Dict:
        result = {
            "status": self.status.value,
            "message": self.message,
            "data": self.data
        }
        if self.error:
            result["error"] = self.error
        return result
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)


class ConnectionManager:
    """WebSocket 连接管理器"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, client_id: str, websocket: WebSocket):
        """接受新连接"""
        await websocket.accept()
        self.active_connections[client_id] = websocket
    
    def disconnect(self, client_id: str):
        """断开连接"""
        if client_id in self.active_connections:
            del self.active_connections[client_id]
    
    async def send_progress(self, client_id: str, progress: ProgressMessage):
        """发送进度消息"""
        if client_id in self.active_connections:
            await self.active_connections[client_id].send_text(progress.to_json())
    
    async def broadcast(self, progress: ProgressMessage):
        """广播消息到所有连接"""
        for connection in self.active_connections.values():
            await connection.send_text(progress.to_json())


# 全局连接管理器
manager = ConnectionManager()
