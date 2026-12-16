# Chapter 01 · 认识智能体

[学习笔记](notes/study_notes.md) · [PDF 阅读版](notes/study_notes.pdf) · [源码复习](notes/review_notes.md) · [基线实验](experiments/01-baseline/README.md)

## 旅行助手

[教程正文](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/docs/zh/part01/chapter01.md) · [原版 main.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter01/travel_assistant/main.py) · [中文注释版](travel_assistant/main_zh.py) · [English comments](travel_assistant/main_en.py)

两份注释版可以分别运行。它们共享[旅行偏好](travel_assistant/documents/A.md)和[行程约束](travel_assistant/documents/B.md)。原版链接固定在学习时的版本，方便对照。

1. 从 [main()](travel_assistant/main_zh.py#L231) 看程序怎样把配置、客户端和计数器交给两个闭包。
2. 在 [agent_loop()](travel_assistant/main_zh.py#L207) 找到两次 append，分别追踪模型回复和工具结果。
3. 对照 [call_model()](travel_assistant/main_zh.py#L139) 和 [run_tool()](travel_assistant/main_zh.py#L173)，观察一次请求如何变成下一轮的输入。

<a id="setup"></a>

## 本地运行

在仓库根目录打开 PowerShell，使用 Python 3.13 和 uv。首次准备环境时执行以下命令。

```powershell
Set-Location chapter01
uv sync --locked
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

在本地填写 .env 的四项设置。然后任选一条命令。每次运行都会请求模型和 Tavily。

```powershell
uv run --locked python -X utf8 travel_assistant/main_zh.py
uv run --locked python -X utf8 travel_assistant/main_en.py
```

两版共享 documents 和本地配置。运行记录写到 travel_assistant/runs 下的独立目录。

[pyproject.toml](pyproject.toml) 声明依赖与版本范围，[uv.lock](uv.lock) 锁定版本。[.env.example](.env.example) 只提供变量名。真实密钥和日常运行日志保留在本地。

## 资料来源

笔记结合 Datawhale 教程、个人思考题和源码注释整理，复习问答与排版有 AI 辅助。笔记中的教程插图沿用原作，相关许可见[仓库说明](../README.md)。
