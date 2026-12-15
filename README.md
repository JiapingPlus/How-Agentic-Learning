# How-Agentic Learning

个人学习仓库，跟随 Datawhale 的 [How-Agentic](https://github.com/datawhalechina/how-agentic) 阅读、调试和实现智能体。

## Chapter 01 · 旅行助手

[中文注释](chapter01/travel_assistant/main_zh.py) · [English comments](chapter01/travel_assistant/main_en.py) · [教程](https://datawhalechina.github.io/how-agentic/zh/#chapter01)

两份脚本可分别运行。相同行号对应相同逻辑。英文版保留原始中文提示词、工具描述和输出文本，以便对照实验。

| 阅读顺序 | 建议观察 |
| --- | --- |
| [main](chapter01/travel_assistant/main_zh.py#L267) → [load_config](chapter01/travel_assistant/main_zh.py#L29) | 初始两条消息从哪里来？两个闭包保存了哪些对象？ |
| [agent_loop](chapter01/travel_assistant/main_zh.py#L240) → [call_model](chapter01/travel_assistant/main_zh.py#L159) | 哪些内容放进 messages？工具说明在哪个字段？ |
| [run_tool](chapter01/travel_assistant/main_zh.py#L198) → [read_document](chapter01/travel_assistant/main_zh.py#L46) 或 [search_web](chapter01/travel_assistant/main_zh.py#L68) | 从 arguments 字符串跟到实际执行，再找结果如何变回字符串。 |
| 回到 agent_loop 和 main | 对照每次 append 前后的列表长度。区分正常返回、异常和日志保存。 |

## 本地运行

在仓库根目录打开 PowerShell，使用 Python 3.13 和 uv。首次准备环境时执行以下命令。

```powershell
Set-Location chapter01
uv sync --locked
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

在本地填写 .env 的四项设置。然后任选一条命令。每次运行都会请求模型和 Tavily，可能消耗额度。

```powershell
uv run --locked python -X utf8 travel_assistant/main_zh.py
uv run --locked python -X utf8 travel_assistant/main_en.py
```

两版共享 documents 和本地配置。运行记录写到 travel_assistant/runs 下的独立目录。发布笔记前请检查其中引用的文件正文和查询内容。

## 后续章节

每章单独管理环境。按需添加 notes/ 存放复盘与流程图，experiments/ 记录单变量实验，implementations/ 保存独立实现。带注释的教程代码与个人实现分开维护。

## 来源与许可

本章改编自 Datawhale [How-Agentic 第一章](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter01)。将原脚本分为两份，重写中英文学习注释，保留原始执行逻辑、示例资料与环境文件。改编内容沿用 [CC BY-NC-SA 4.0](LICENSE)。第三方依赖各自遵循其原许可。
