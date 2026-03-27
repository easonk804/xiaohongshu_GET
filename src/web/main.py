"""FastAPI Web 服务入口"""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import uvicorn

from ..config.settings import settings
from .routes import chat

# 静态文件和模板目录
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

# 创建 FastAPI 应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# 模板引擎
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# 注册路由
app.include_router(chat.router)


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭时释放浏览器资源"""
    await chat.task_scheduler.close()


@app.get("/", summary="首页")
async def index(request: Request):
    """返回首页"""
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "app_name": settings.app_name}
    )


@app.get("/health", summary="健康检查")
async def health():
    """健康检查端点"""
    return {"status": "ok", "version": settings.app_version}


def run():
    """启动服务"""
    uvicorn.run(
        "src.web.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )


if __name__ == "__main__":
    run()
