# 小红书智能浏览 Agent

基于 Playwright 和 LLM 的小红书智能浏览助手，支持自然语言交互，自动完成搜索、浏览、分析等任务。

## 功能特性

- **自然语言交互** - 用中文描述需求，自动识别意图并执行
- **智能搜索** - 搜索小红书帖子内容
- **帖子浏览** - 自动浏览帖子详情页
- **账号浏览** - 浏览博主主页信息
- **博主分析** - 筛选优质博主，分析流量数据
- **多 LLM 支持** - 通义千问、智谱 GLM、DeepSeek

## 项目结构

```
xhs_agent/
├── cli.py                 # CLI 入口
├── src/
│   ├── agent/             # Agent 核心逻辑
│   │   ├── intent_recognizer.py   # 意图识别
│   │   ├── task_scheduler.py      # 任务调度
│   │   └── result_formatter.py    # 结果格式化
│   ├── browser/           # 浏览器自动化
│   │   ├── base_browser.py        # 基础浏览器
│   │   ├── search_browser.py      # 搜索浏览
│   │   ├── post_browser.py        # 帖子浏览
│   │   └── account_browser.py     # 账号浏览
│   ├── llm/               # LLM 客户端
│   └── web/               # Web 服务
├── config/                # 配置模块
└── tests/                 # 测试文件
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 配置环境

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置 LLM API Key：

```env
LLM_PROVIDER=tongyi
DASHSCOPE_API_KEY=your_api_key_here
```

### 3. 运行 CLI

```bash
python cli.py
```

示例交互：

```
请输入需求: 搜索物理教学博主
请输入需求: 筛选美妆领域流量好的博主，分析原因
请输入需求: 帮我看看这个帖子 https://xhslink.com/xxx
```

### 4. 运行 Web 服务

```bash
uvicorn src.web.main:app --host 0.0.0.0 --port 8000
```

## 配置说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `LLM_PROVIDER` | LLM 提供商 (tongyi/glm/deepseek) | tongyi |
| `BROWSER_HEADLESS` | 无头模式 | false |
| `BROWSER_TIMEOUT` | 浏览器超时(毫秒) | 30000 |
| `MAX_POSTS_PER_TASK` | 单次任务最大帖子数 | 10 |

## 开发

### 运行测试

```bash
pytest tests/
```

### 代码风格

项目使用 Python 类型提示和 Pydantic 数据验证。

## 许可证

[MIT License](LICENSE)

## 贡献

欢迎提交 Issue 和 Pull Request。
