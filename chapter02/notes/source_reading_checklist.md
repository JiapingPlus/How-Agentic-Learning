# Chapter02 Python 源码阅读清单

本章主链路

```text
run.py
  → 读取配置，创建模型客户端
  → harness.py 组装工具、插件和系统提示
  → loop.py 调用模型
  → registry.py 校验参数，执行工具
  → 将工具结果追加到 messages，再次调用模型
  → 模型返回最终回复，run.py 写入 answer.md
```

行程保存流程

```text
read_plan() 读取当前版本
  → save_plan(expected_version=...) 校验版本，写入 itinerary.md
  → read_plan() 回读正文，核对保存结果
```

第二章沿用第一章的行动循环。`model` 负责请求模型，`run_tool` 负责执行工具。Harness 在循环外管理工具登记、参数校验、调用预算和外部连接。

路径默认相对于 [code/chapter02/travel_assistant/](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/)。五个实验目录与它平级。

[部署与函数速查](#base) · [第一优先级](#core) · [第二优先级](#plugins) · [第三优先级](#experiments) · [推荐阅读路线](#review)

**travel_assistant 文件协作图**

![travel_assistant 内部 15 个 Python 文件的调用关系](images/00-travel_assistant.svg)

**第一遍只看图的上半部。** 打开 `loop.py` 第 3–15 行，先找 `model(messages)` 和 `run_tool(call)`。再看 `harness.py` 第 74–99 行，前者取 `registry.definitions()` 后调用模型，后者对应 `registry.execute`。

**跟一次保存请求。** 在 `registry.py` 找到 `handler(**arguments)`。当工具名是 `save_plan`，就跳到 `plan_tools.py` 第 36 行。保存结果回到 `loop.py`，按 `tool_call_id` 追加到消息里。下一轮模型可以请求回读。

<a id="base"></a>

## 部署与基础

### 运行入口

| 想看什么 | 入口 | 谁决定下一步 |
|---|---|---|
| 最短的工具调用 | [follow_along.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py) | 脚本手写请求，不需要模型 |
| 完整杭州两日游 | [run.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/run.py) | 模型根据历史消息和本轮工具定义选择动作 |
| 参数错误、冲突、反馈丢失 | 2-1、2-2 | 实验脚本按固定顺序调用真实工具，用断言检查结果 |
| 路线、技能、可见性 | 2-3、2-4、2-5 | 实验脚本选配置，复用同一个 `run_agent` |

### 环境与开关

[项目配置](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/pyproject.toml) 支持 Python 3.12、3.13。下面的 PowerShell 命令从仓库根目录开始，按需选择入口。阅读源码可以跳过安装。

```powershell
Set-Location code/chapter02/travel_assistant
uv sync --locked
uv run --locked python follow_along.py
```

基础版读取本目录的 `.env`，已有环境变量优先。按 [.env.example](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/.env.example) 核对 `BOOK_BASE_URL`、`BOOK_API_KEY`、`BOOK_MODEL`。下面各行是独立选项。模型、搜索或地图请求可能产生费用。

```powershell
uv run --locked python run.py
uv run --locked python run.py --skill --discovery
uv sync --locked --extra mcp
uv run --locked --extra mcp python run.py --mcp
uv run --locked --extra mcp python ../2-3_mcp_connection/run_experiment.py --check
```

- [config.toml](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/config.toml) 默认关闭三个插件。对应配置与 `--mcp`、`--skill`、`--discovery` 取逻辑或。`--maps` 单独控制高德，需 `AMAP_API_KEY` 和 MCP 依赖。[地图配置说明](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/地图服务配置.md)
- 缺少 `TAVILY_API_KEY` 时，`search_web` 仍在登记表中，执行会返回失败（看到工具名称只能证明它已被提供）。
- 默认任务从 [A.md](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/documents/A.md) 取偏好，从 [B.md](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/documents/B.md) 取约束。核对时抓住每天步行最多 8 公里、第二天 17:00 前回龙翔桥、总预算约 1500 元。后面的实验另有任务条件。

### 运行记录

`run.py` 默认每次新建 `runs/时间戳-随机后缀/`。两次独立启动通常会读到两份不同的行程。

| 要回答的问题 | 查哪里 | 谁写的 |
|---|---|---|
| 实际保存了什么？ | `itinerary.md` | `save_plan` 成功替换目标文件 |
| 模型最后怎么说？ | `answer.md` | `main` 写入循环返回的正文 |
| 保存后到底有没有回读？ | `messages.json` 中依次找保存、反馈、回读、反馈，用 ID 配对 | `run_agent` 在循环的 `finally` 中保存，组装阶段失败可能没有 |
| 当时模型能看到哪些定义？ | `requests.jsonl` 每行的 `tools` 和 `messages` | `model` 发请求前记录 |
| 服务返回了多少用量？ | `usage.jsonl`，缺失用量时可为 `null` | `model` 收到响应后记录，请求失败时两份行数可能不同 |

交互记录含输入资料与工具结果，分享前先检查隐私。

## 按功能查函数

点击函数名可查看源码。

### 启动与组装

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`main()` L18](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/run.py#L18) | 解析参数、检查预算和密钥、建立输出目录及客户端 | 用 `asyncio.run` 启动 `run_agent`，正常返回后写答复 |
| [`run_agent()` L66](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L66) | 建立系统和用户消息，调度循环并保存历史 | 从 `assemble` 取得组件，把 `model` 和 `registry.execute` 传给循环 |
| [`assemble()` L40](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L40) | 按开关组装提示词与工具，管理连接的存续时间 | 先调 `create_registry`，再接 Skill、资料、地图、发现，退出时由 `AsyncExitStack` 清理 |
| [`create_registry()` L20](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L20) | 为本次任务创建登记表和独立搜索计数 | 登记 `search`，调用 `register_plan_tools`，资料读取稍后加入 |
| [`search()` L24](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L24) | 内层函数，用 `nonlocal` 累计搜索次数，检查客户端 | 模型看到的 `search_web` 先进入这里，再转给同名底层函数 |
| [`model()` L74](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L74) | 每轮重新取工具定义、记录请求与用量、校验模型回复 | 调 `complete`，检查结束原因、角色和本轮调用 ID，再把消息交回循环 |
| [`agent_loop()` L3](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3) | 保存模型回复，逐个执行请求，追加带 ID 的结果 | 无工具请求就返回正文，轮数用完仍未结束则抛错 |

### 工具登记与执行

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`ToolRegistry.__init__()` L8](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L8) | 初始化工具表、计数、上限、事件和可见范围 | 同一轮任务里的插件、模型适配函数和循环共享这个实例 |
| [`object_schema()` L55](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L55) | 把传入字段都设为必填，拒绝多余字段 | 给 `add` 提供参数规则，发现工具因有可选字段而自行构造规则 |
| [`add()` L15](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L15) | 拒绝重名，检查规则本身是否合法，保存描述、规则和执行函数 | 后续 `definitions` 取前两项，`execute` 找到实际函数 |
| [`definitions()` L21](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L21) | 按 `visible` 过滤并生成模型可读的工具列表 | 由 `model` 每轮读取，Python 函数留在本地 |
| [`execute()` L30](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L30) | 计数、解析 JSON、检查可见性、校验实参、调用函数、记录事件 | 返回 JSON 字符串给循环，常见错误转成失败反馈，超出总预算直接抛错 |

### 资料与行程

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`read_document()` L6](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/travel_tools.py#L6) | 检查路径，限制在 `documents/` 内，读取 UTF-8 正文 | 基础版直接登记，MCP 版由独立进程复用 |
| [`search_web()` L22](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/travel_tools.py#L22) | 检查查询，向 Tavily 取最多 3 条结果，每条摘要截到 1500 字符 | 接收 `search` 传入的客户端，返回标题、网址和摘要 |
| [`register_plan_tools()` L11](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L11) | 准备目录和一把锁，登记读、写两个工具 | 内层函数共享本次输出目录和锁，模型无法指定任意目录 |
| [`path_for()` L16](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L16) | 只允许 `itinerary.md`，拒绝符号链接 | 读写两边都先确定目标 |
| [`snapshot()` L24](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L24) | 不存在时给出 `missing`，存在时从同一份字节计算 SHA-256 并解码正文 | 供读取、写前比较、写后取新版本复用 |
| [`read_plan()` L32](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L32) | 持锁返回 `exists/version/text` 等字段 | 写前提供依据，写后确认正文，冲突后取最新内容 |
| [`save_plan()` L36](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L36) | 比较 `expected_version`，匹配才写临时文件并替换，最后清理 | 冲突返回 `version_conflict`，成功返回新版本，核对正文仍需 `read_plan` |

### 模型客户端

以下三个短方法名 `request`、`complete`、`models` 都属于 `ChatCompletionsClient`。

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`ChatCompletionsClient.__init__()` L21](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L21) | 检查根地址并构造 HTTP 客户端 | 入口传入密钥和地址，后续请求共用 |
| [`NoRedirect.redirect_request()` L9](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L9) | 返回 `None`，阻止自动跟随重定向 | 被客户端的 opener 使用 |
| [`complete()` L75](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L75) | 复制消息，带上本轮工具，设置自动选工具、非流式回复 | 调 `request` 请求 `/chat/completions`，返回请求体和响应，`model` 取后者 |
| [`request()` L35](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L35) | 发送带鉴权的请求、解析 JSON，区分 HTTP、连接与解析错误 | 供 `complete` 与 `models` 共用 |
| [`APIError.__init__()` L13](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L13) | 保存 HTTP 状态码与提示信息 | `request` 抛出，`models` 可按状态码分支处理 |
| [`models()` L61](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L61) | 查询并校验模型 ID 列表，部分状态码转成 `ModelListUnavailable` | 本章主入口直接读 `BOOK_MODEL`，不会先调用这里 |

### 插件

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`register_skill()` L7](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skill.py#L7) | 注册加载工具，返回简短技能提示 | `assemble` 把提示追加到系统消息 |
| [`load_skill()` L10](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skill.py#L10) | 读取固定的 [travel-plan 指南](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skills/travel-plan/SKILL.md) | 参数规则只允许 `travel-plan`，正文通过工具消息进入历史 |
| [`register_discovery()` L4](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/discovery.py#L4) | 注册发现入口，把可见集合初始化为仅含该入口 | `assemble` 最后接入，影响 `definitions` 和 `execute` |
| [`discover_tools()` L5](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/discovery.py#L5) | 空参列目录，传名字则检查后扩展可见集合并返回定义 | 下一轮 `model` 重新生成工具列表，未知名会让整批加载失败 |
| [`document_service()` L10](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py#L10) | 启动 stdio 子进程，初始化会话，查找资料工具定义 | 给登记表绑定 `read_remote`，在 `yield` 期间维持连接 |
| [`read_remote()` L25](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py#L25) | 从工作线程向事件循环提交读取请求，等待最多 35 秒，超时取消并抛错 | 优先取结构化结果，否则提取文本，异常由 `execute` 处理 |
| [`read_document()` L15](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/documents_server.py#L15) | 在子进程中暴露同名 MCP 工具 | 调用别名 `read_local_document`，复用 `travel_tools.py` 的路径检查 |
| [`map_service()` L38](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L38) | 读取地图 Key，建立 HTTP 会话，逐页获取定义 | 交给 `register_remote`，由 `assemble` 管理退出 |
| [`register_remote()` L12](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L12) | 核对四项所需工具，仅登记指定名称 | 从服务获取参数规则，用 `handler` 给每个名字配执行函数 |
| [`handler()` L14](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L14) | 固定当前工具名，返回专属的 `invoke` | 避免循环中创建的函数最终都指向最后一个名字 |
| [`invoke()` L15](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L15) | 把地图调用提交到会话所在事件循环，等待最多 65 秒 | 超时取消并反馈失败，成功返回 `source/data`，还要检查业务数据 |

### 练习、实验与报告

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`invoke()` L46](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py#L46) | 手工生成带 ID 的调用并解码结果 | 文件顶层先演示读取 A.md，再用它完成读、写、回读 |
| [`main()` L15](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-1_validation_update/run_experiment.py#L15) | 在临时目录模拟无效参数、他人修改、过期写入和合并 | 调本文件的 `invoke`，断言后输出报告、行程和 JSON |
| [`invoke()` L24](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-1_validation_update/run_experiment.py#L24) | 把关键字参数包装成请求 | 直调 `execute`，跳过模型和消息配对 |
| [`main()` L15](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py#L15) | 替换一次保存函数，比较第一次反馈、重试和回读 | 配合下面两个内层函数验证实际文件状态 |
| [`lose_first_reply()` L24](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py#L24) | 真正保存后恢复原函数，再主动抛超时 | `execute` 收到异常，第二次调用已走原保存逻辑 |
| [`invoke()` L32](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py#L32) | 包装请求并解码反馈 | 用相同参数连续保存两次，再读取行程 |
| [`check()` L21](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/route_experiment.py#L21) | 接入地图并实际查询杭州龙翔桥 | `--check` 走 `assemble → execute`，不调用模型，仍会访问地图 |
| [`main()` L32](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/route_experiment.py#L32) | 根据模式选任务和对照组，每组单独建目录 | 正常实验调用 `run_agent`，收集历史、用量和文件给 `write_report` |
| [`write_report()` L6](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/experience_report.py#L6) | 把多组结果和可展开的依据写成 `experience.html` | 前两个实验和路线实验共享 |
| [`esc()` L7](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/experience_report.py#L7) | 把值转成字符串并转义 HTML 特殊字符 | 在 `write_report` 拼装标题、正文和详情时使用 |
| [`error_kind()` L20](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/experience_report.py#L20) | 递归提取异常组中的异常类型 | 路线实验只展示错误类型，避免输出服务原始报文 |

<a id="core"></a>

## 第一优先级　必须精读

- [ ] **[follow_along.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py)**
  - 手动构造一次工具请求，不调用模型。
- [ ] **重点阅读**
  - `call`、`registry.execute(call)`、`messages.append(...)`。
  - [第 54 行](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py#L54)的 `before → saved → after`。
- [ ] **重点学习**
  - `function.name` 如何对应到 Python 函数。
  - `arguments` 如何从 JSON 字符串转成函数参数。
  - 保存后如何用 `after["text"] == text` 核对文件内容。

- [ ] **[run.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/run.py)**
  - 旅行助手的命令行入口。
- [ ] **重点阅读**
  - `main()` 读取配置、合并插件开关、初始化客户端、创建输出目录。
  - `asyncio.run(run_agent(...))` 启动任务。
- [ ] **重点学习**
  - `config.toml`、`.env` 和命令行参数各自控制什么。
  - `answer.md` 由 `main()` 写入，`itinerary.md` 由 `save_plan()` 写入。
- [ ] **特别注意**　每次运行创建新目录。模型回复“已保存”时，还要检查本次目录中的行程文件。

- [ ] **[harness.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py)**
  - 本章的核心文件。建议分三遍读。
  1. `run_agent()` 初始化消息，把 `model` 和 `registry.execute` 传给 `agent_loop()`。
  2. `create_registry()` 登记基础工具，`assemble()` 选择资料读取方式、加载插件、拼接系统提示。
  3. 内层 `model()` 获取本轮工具定义、调用模型、检查回复、记录请求和用量。
- [ ] **重点学习**
  - `search()` 如何通过闭包保留搜索客户端和本次任务的搜索次数。
  - `model()` 为什么每轮都要重新调用 `registry.definitions()`。
  - `AsyncExitStack` 如何让 MCP 会话在整个行动循环中保持连接。
  - `finally` 在循环异常退出时如何保存 `messages.json`。
- [ ] **特别注意**　三个预算分别计数。
  - `max_calls = 10`，最多请求模型 10 次。
  - `max_tools = 16`，参数校验失败也占一次工具调用。
  - `max_searches = 4`，进入搜索函数后才计数。没有搜索密钥也会消耗次数。

- [ ] **[loop.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py)**
  - 沿用第一章的行动循环。
- [ ] **重点阅读**
  - `reply = model(messages)` 获取模型回复。
  - `for call in calls` 依次执行同一轮的多个工具请求。
  - `tool_call_id = call["id"]` 将工具结果与请求配对。
- [ ] **重点学习**
  - 一次模型调用可以产生多次工具调用。
  - 同一轮的工具按顺序执行。模型到下一轮才看到返回结果。
  - 回复中没有工具请求时，循环直接返回正文，不检查文件是否已保存。

- [ ] **[registry.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py)**
  - 统一管理工具定义、参数校验和实际执行。
- [ ] **重点阅读**
  - `object_schema()`、`add()` 定义参数规则，登记描述、Schema 和执行函数。
  - `definitions()` 生成模型可见的工具列表。
  - `execute()` 解析参数、检查可见性、校验参数、执行函数、记录事件。
- [ ] **重点学习**
  - 注册时检查 Schema 本身，执行时检查模型传入的参数。
  - `handler(**arguments)` 如何调用不同的 Python 函数。
  - `events` 保存本地执行结果，`messages` 保存模型与工具的交互记录。
- [ ] **特别注意**　参数错误会返回失败消息，模型可以修正。超出工具总预算会直接抛出异常，终止循环。

- [ ] **[plan_tools.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py)**
  - 负责本次行程的读取、保存和版本冲突检查。
- [ ] **重点阅读**
  - `register_plan_tools()` 如何让两个工具共用输出目录和锁。
  - `snapshot()` 如何用文件内容计算 SHA-256 版本。
  - `read_plan()` 返回的 `version` 如何成为 `save_plan()` 的 `expected_version`。
- [ ] **重点学习**
  - 文件不存在时用 `missing` 表示初始版本。
  - 版本不一致时返回 `version_conflict`，调用方需要重读、合并、再保存。
  - 临时文件和 `os.replace()` 如何避免留下只写了一部分的文件。
- [ ] **特别注意**　同一次注册的读写函数共用一把锁。它不能保证跨进程并发写入安全。

<a id="plugins"></a>

## 第二优先级　工具与插件

- [ ] **[travel_tools.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/travel_tools.py)**
- [ ] **重点阅读**
  - `read_document()` 对相对路径、目录范围和文件类型的检查。
  - `search_web()` 对查询长度、搜索结果数量和摘要长度的限制。
- [ ] **重点学习**
  - `read_document()` 读用户资料，`read_plan()` 读本次生成的行程。
  - `harness.search()` 控制预算，`travel_tools.search_web()` 调用 Tavily。

- [ ] **[plugins/skill.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skill.py) 与 [SKILL.md](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skills/travel-plan/SKILL.md)**
- [ ] **重点阅读**
  - `register_skill()` 返回的简短提示。
  - `load_skill()` 返回的完整指南。
- [ ] **重点学习**
  - 启用技能、读取指南、按指南执行是三个步骤。
  - 在 `messages.json` 中查找 `load_skill` 的返回内容，再核对后续路线查询和回读记录。

- [ ] **[plugins/discovery.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/discovery.py)**
- [ ] **重点阅读**
  - `register_discovery()` 初始化 `visible`。
  - `discover_tools()` 不传名称时列目录，传入名称时加载定义。
- [ ] **重点学习**
  - `definitions()` 控制模型能看到什么，`execute()` 检查请求的工具能否执行。
  - 对比 `requests.jsonl` 中加载前后的 `tools` 字段。
- [ ] **特别注意**　工具已登记但尚未加载时，即使模型猜中名称也无法调用。

- [ ] **[plugins/mcp_bridge.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py) 与 [plugins/documents_server.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/documents_server.py)**
- [ ] **重点阅读**
  - `document_service()` 启动子进程、建立会话、获取并登记工具定义。
  - `read_remote()` 通过 `session.call_tool()` 调用服务端的 `read_document()`。
- [ ] **重点学习**
  - 本地读取和 MCP 读取最终都调用 `travel_tools.read_document()`。
  - `asyncio.to_thread()` 把同步循环放到工作线程。
  - `run_coroutine_threadsafe()` 把 MCP 请求交回事件循环。

- [ ] **[plugins/maps.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py)**
- [ ] **重点阅读**
  - `map_service()` 建立会话，分页获取工具定义。
  - `register_remote()` 筛选四个地图工具，`handler(name)` 为每个工具绑定名称。
- [ ] **重点学习**
  - `maps_text_search → maps_search_detail → maps_direction_walking` 对应查候选地点、取坐标、查步行路线。
  - `maps_geo` 将地址转成坐标，门牌坐标未必对应景点入口。
- [ ] **特别注意**　`--mcp` 用于本地资料服务，`--maps` 用于高德地图。地图返回 `ok=true` 后还要核对 `data` 中的路线、距离和时间。

<a id="experiments"></a>

## 第三优先级　用实验确认行为边界

- [ ] **[2-1 参数校验与版本冲突](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-1_validation_update/run_experiment.py)**
- [ ] **重点阅读**
  - `invalid` 传入数字正文，检查原文件字节是否保持不变。
  - `peer` 先补充 16:00 前返程，`stale` 再用旧版本写入。
  - `latest → fixed → after` 重新读取、合并修改、核对返程要求。
- [ ] **重点学习**　参数错误在登记表被拒绝，版本冲突在保存函数中被拒绝。合并后的正文由实验脚本提供。

- [ ] **[2-2 保存结果恢复](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py)**
- [ ] **重点阅读**
  - `lose_first_reply()` 先执行真实保存，再抛出 `TimeoutError`。
  - `unknown` 收到失败反馈，`retried` 原样重试发生版本冲突。
  - `observed` 回读文件，确认内容已经写入。
- [ ] **重点学习**　保存结果不确定时，先回读当前状态。盲目重试可能造成版本冲突。

- [ ] **[2-3 地图连接](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-3_mcp_connection/run_experiment.py)**
  - 重点阅读 [route_experiment.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/route_experiment.py) 的 `check()` 和 `main("route")`。
  - `--check` 只查询龙翔桥，不调用模型。
  - 完整任务核对龙翔桥、断桥残雪、平湖秋月之间的两段步行路线。

- [ ] **[2-4 技能使用](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-4_skill_adoption/run_experiment.py)**
  - 对比关闭和开启 Skill 的两组结果。
  - 检查是否读取指南，超过 3 公里后是否重新查询、保留修改前后的路线。
  - 示例行程见[第一组](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-4_skill_adoption/example/1/itinerary.md)和[第二组](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-4_skill_adoption/example/2/itinerary.md)。

- [ ] **[2-5 工具可见性](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-5_tool_visibility/run_experiment.py)**
  - 两组都开启 Skill，只改变工具加载方式。
  - 对比首次工具列表、发现工具调用次数、累计用量和最终行程。
  - 首轮工具定义减少，模型调用轮数可能增加。

## 不需要认真精读

- [model_client.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py) 重点看 `complete()` 如何传入 `messages` 和 `tools`。HTTP 错误提示和模型列表查询可略读。
- [experience_report.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/experience_report.py) 了解 `write_report()` 的输入与输出即可。
- 2-3 至 2-5 的入口脚本只负责选择模式，实验逻辑集中在 `route_experiment.py`。
- `uv.lock`、`requirements*-lock.txt` 用于固定依赖版本。

<a id="review"></a>

## 推荐阅读路线

```text
follow_along.py → run.py → harness.py → loop.py
→ registry.py → plan_tools.py → 实验 2-1、2-2
→ travel_tools.py → Skill → Discovery → MCP → Maps
→ route_experiment.py → 实验 2-3 至 2-5
```
