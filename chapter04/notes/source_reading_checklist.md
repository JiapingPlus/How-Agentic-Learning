# Chapter04 Python 源码阅读清单

本章主链路

```text
run.py 读取配置，按开关启用本地资料和偏好记忆
  → harness.py 登记工具，追加本轮用户消息
  → loop.py 调用 model(messages)
  → build_input() 核对资料版本，读取当前有效的偏好
  → context.py 组装 view，client.complete() 提交 view 和 tools
  → 有工具请求，执行后将结果追加到 messages，再次调用模型
  → 没有工具请求，返回正文，run.py 写入 answer.md
```

新会话里还记得每天最多走几公里吗？

```text
用户说“这次杭州旅行每天最多走 5 公里，请帮我记住”
  → 模型调用 propose_memory，引用本轮原话，提出候选值 5
  → 助手回复后，用户在终端输入 y，accept() 调用 confirm() 写入数据库
  → 输入 /new，清空聊天历史和当前任务状态
  → 再问步行上限，build_with_memory() 从同一用户、同一行程读出 5
```

第四章沿用第三章的上下文组装器。这次在 `build()` 前多看一步。上一轮读到的指南改过了怎么办？上一轮说过的步行上限，清空历史后还能从哪里读到？

路径默认相对于 [code/chapter04/travel_assistant/](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/)。三个实验目录与它平级。

[部署与函数速查](#base) · [第一优先级](#core) · [第二优先级](#memory) · [第三优先级](#experiments) · [推荐阅读路线](#review)

**travel_assistant 文件协作图**

![从组装模型输入到回读杭州东站原文、确认并重新读取步行上限](images/00-travel_assistant.svg)

**第一遍只看图的上半部。** 从 [loop.py 第 5 行](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/loop.py#L5) 的 `model(messages)` 跳到 [harness.py 的 model()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/harness.py#L105)。打开 `build_input()`，依次找出两个开关。只开资料检索时，最后一行交给谁？两个都开时，函数在哪里返回？

**跟一次原文回读。** 在 `practice.py` 的 `retrieve` 分支找出两个 `for`。第一个打印命中片段，第二个往前、往后各多读一段。对照杭州指南，找出地下出站口、两座地铁站和更新日期。

<a id="base"></a>

## 部署与基础

### 运行入口

| 想看什么 | 入口 | 谁决定下一步 |
|---|---|---|
| 两篇指南怎样切成片段 | [practice.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/practice.py) 的 `documents`、`chunks` | 脚本读取两篇，展示杭州指南的前六段 |
| 搜到片段后怎样回读 | `retrieve` | 脚本逐条扩大命中区间 |
| 步行上限从 8 改为 5 | `memory` | 脚本在临时库中写入两次，再组装输入 |
| 查杭州东站、记住偏好 | [run.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/run.py) | 模型选择工具，用户逐项确认是否保存 |

### 环境与开关

[项目配置](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/pyproject.toml) 支持 Python 3.12、3.13。下面的 PowerShell 命令从仓库根目录开始。阅读源码可以跳过安装。

```powershell
Set-Location code/chapter04/travel_assistant
uv sync --locked
uv run --locked python practice.py documents
uv run --locked python practice.py chunks
uv run --locked python practice.py retrieve
uv run --locked python practice.py memory
```

四项练习都不调用生成模型。要让助手自己选择工具，按 [.env.example](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/.env.example) 配置 `BOOK_BASE_URL`、`BOOK_API_KEY`、`BOOK_MODEL`。纯本地资料问答无需网页搜索密钥。下面两条命令会调用模型，可能产生费用。

```powershell
uv run --locked python run.py --knowledge --once
uv run --locked python run.py --knowledge --memory
```

- 第一条按 [config.toml](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/config.toml) 的 `knowledge_task` 询问杭州东站，回答后退出。第二条可以继续聊天，用 `/memory` 查偏好，`/new` 开新会话，`/quit` 退出。
- 默认使用词项检索。向量检索、融合与重排要加装 `uv sync --locked --extra retrieval`，运行时也在 `uv run --locked` 后加 `--extra retrieval`。首次使用可能下载模型权重。

### 运行记录

| 要回答的问题 | 到哪里看 | 重点核对 |
|---|---|---|
| 工具当时返回了什么？ | `runs/` 本次目录的 `messages.json` | 按 `tool_call_id` 对齐请求和结果 |
| 下一次实际提交了什么？ | `requests.jsonl` | 找资料版本、当前约束和工具定义 |
| 当前回答引用了哪段？ | `answer.md` 和工具结果 | 文件名、版本、字符范围和原文 |
| 重启后还记得什么？ | `workspace/preferences.sqlite` | 按用户、行程、字段查，另看有效时间 |

## 按功能查函数

点击函数名可查看源码。

### 本地练习与原文回读

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`main()` L14](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/practice.py#L14) | 分四步展示资料和偏好 | 前两步看原文，后两步看回读和组装 |
| [`documents()` L22](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L22) | 扫描目录下的 Markdown 文件 | 按文件名保存正文和正文的 SHA-256 摘要 |
| [`chunks()` L34](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L34) | 按字符位置切分，保留重叠部分 | 每段都带文件名、版本、起止位置 |
| [`terms()` L12](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L12) | 英文和数字按连续串取词，中文取相邻双字 | 查询和片段共用同一套规则 |
| [`rank_lexical()` L48](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L48) | 用 BM25 评分，过滤没有共同词项的片段 | 把分数放回来源记录，按分数降序排列 |
| [`search()` L62](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L62) | 读取、切分、排序，默认取前三条 | 未传排序器时调用 `rank_lexical` |
| [`read_source()` L71](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L71) | 重新读文件，核对版本和字符区间 | 返回指定正文、全文长度和 `partial` |
| [`register_knowledge()` L121](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L121) | 登记检索与回读工具 | 把资料目录和排序方法绑定在工具里 |

### 行动循环与模型输入

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`main()` L44](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/run.py#L44) | 解析开关，准备状态、历史和组装器 | 每轮启用记忆时新建一个审核对象 |
| [`assemble()` L44](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/harness.py#L44) | 按开关登记工具，补充系统提示 | 检索、读取偏好和提议保存各有入口 |
| [`run_agent()` L98](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/harness.py#L98) | 加入用户消息，启动循环，保存历史 | 把内部函数 `model` 和工具执行方法传给循环 |
| [`agent_loop()` L3](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/loop.py#L3) | 追加回复，按请求逐个执行工具 | 有工具结果就再调一次 `model` |
| [`model()` L105](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/harness.py#L105) | 获取工具定义，组装并记录请求 | 把 `view` 和 `tools` 交给客户端 |
| [`build_input()` L86](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/harness.py#L86) | 按开关刷新资料、合并记忆 | 没有开启记忆时直接调用原组装器 |
| [`refresh_evidence()` L88](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L88) | 逐条检查历史工具结果中的版本 | 将失效结果换成提示，保留原历史 |
| [`ContextBuilder.build()` L119](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/context.py#L119) | 估算必留内容，再尝试放入旧轮次 | 当前约束放在当前轮之前 |

### 候选偏好与跨会话读取

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`user_update()` L22](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/run.py#L22) | 解析步行、预算和返程命令 | 修改传入的任务状态，返回本轮用户消息 |
| [`MemoryReview.register()` L36](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory_review.py#L36) | 登记 `propose_memory` | 绑定本轮的 `propose` 方法 |
| [`propose()` L16](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory_review.py#L16) | 检查字段、原话和值，记录预期版本 | 按字段暂存候选，相同已存值无需再确认 |
| [`ask()` L50](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory_review.py#L50) | 展示前值、新值与原话，逐项询问 | 用户同意才调用 `accept` |
| [`accept()` L43](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory_review.py#L43) | 取出候选并提交预期版本 | 成功后移除候选，返回新版本 |
| [`database()` L14](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L14) | 打开 SQLite 连接，必要时建表 | 读写共用同一张 `preferences` 表 |
| [`timestamp()` L30](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L30) | 检查时区，统一换算到 UTC | 写入和按时间查询都用它 |
| [`latest_revision()` L37](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L37) | 查询指定范围和字段的最大版本号 | 还没有记录时返回 0 |
| [`confirm()` L58](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L58) | 检查有效区间和预期版本，追加一行 | 保存、修改、撤回都递增版本 |
| [`current()` L44](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L44) | 筛选有效记录，每个字段取一条 | 选好版本后再按需过滤撤回项 |
| [`register_memory()` L81](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L81) | 登记无参数的 `read_memory` | 用户、行程和查询时刻由程序绑定 |
| [`build_with_memory()` L87](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L87) | 读取偏好，叠加当前任务状态 | 更新输入副本中的旧读取结果，再组装 |

### 排序方法与随文实验

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`make_ranker()` L19](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/retrieval.py#L19) | 按模式选择排序方法 | 词项模式返回 `None`，其余返回内部函数 |
| [`check_length()` L13](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/retrieval.py#L13) | 按分词器检查输入长度 | 重排时要把问题和片段配对检查 |
| [`embeddings()` L42](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/retrieval.py#L42) | 编码正文，缓存最近一组文本 | 同一排序器可在多次提问时复用 |
| [`rank()` L48](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/retrieval.py#L48) | 编码问题，按向量相似度找片段 | 根据模式继续融合或重排 |
| [`fuse()` L2](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/fusion.py#L2) | 按来源和区间合并名次 | 同一路去重，不同路的贡献累加 |
| [`main()` L55](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/4-1_semantic_retrieval/run_experiment.py#L55) | 复制资料，按检索方法逐题比较 | 每个命中再回读附近原文 |
| [`main()` L122](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/experience.py#L122) | 准备问答或记忆实验，逐轮调用助手 | 实验 4-2 和 4-3 共用这个入口 |
| [`evidence()` L31](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/experience.py#L31) | 从最后一条用户消息开始查工具结果 | 分别收集检索命中和成功回读 |
| [`page()` L51](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/experience.py#L51) | 展示回答、原文或偏好变化 | 同时写出页面和逐轮记录 |

<a id="core"></a>

## 第一优先级　必须精读

- [ ] **[practice.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/practice.py) 与 [knowledge.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py)**
  - 从 `documents`、`chunks` 开始，先不接模型。
- [ ] **重点阅读**
  - `documents()` 给整篇正文算一次版本。翻到 `chunks()`，看同一篇文章切出来的片段共用哪些字段。
  - `size=420`、`overlap=100`。从 0 开始，每次往后移 320 个字符。前两段分别是 `[0, 420)`、`[320, 740)`。
- [ ] **重点学习**
  - 对照练习里的 `assert`，从原文取出 `text[320:420]`。这 100 个字符在第一段的末尾，也在第二段的开头。
  - 在纸上写出“杭州东站地铁”的词项。沿着 `terms()` 应当读到“杭州、州东、东站、站地、地铁”。只命中“地铁”的苏州片段能不能参加排序？
- [ ] **特别注意**　`rank_lexical()` 检查的是集合有没有交集。分数高低用于排列候选，回答里的每个条件还要回到原文核对。

- [ ] **[search()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L62) 与 [read_source()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L71)**
- [ ] **重点阅读**
  - 第一次看 `retrieve`，把打印分数的循环折起来。只跟第二个循环里的 `name`、`version`、`start` 和 `end`。
  - 假设命中杭州指南的 `[1600, 2020)`，前后各扩 250 个字符，回读范围就是 `[1350, 2270)`。遇到文首、文末则由 `max` 和 `min` 截住。
- [ ] **重点学习**
  - 打开 [杭州指南第 35 行](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/cases/long_guide/knowledge/hangzhou.md#L35)。从字符 2005 开始找地下出站口，再从 2035 开始找地铁。只读到 2020，能回答哪一半？
  - 把范围再往后放到 2300。核对火车东站站的 1、4 号线和火车东站（东广场）站的 6、19 号线，再找这段末尾的更新日期。
- [ ] **特别注意**　`end` 对应的字符不包含在内。一次最多回读 2000 个字符。`partial=True` 表示只取了全文的一部分，先判断问题需要的条件是否已经读全。

- [ ] **[harness.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/harness.py) 与 [knowledge.py 的 refresh_evidence()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/knowledge.py#L88)**
- [ ] **重点阅读**
  - `assemble()` 登记工具。`model()` 每次提交前都调用 `build_input()`，后者先核对资料，再按开关决定是否读取记忆。
  - `refresh_evidence()` 先复制消息，用请求 ID 找出工具名。遇到 `read_archive`，再从 `text` 中解析一次工具结果。
- [ ] **重点学习**
  - 假设上次检索命中三段，只有一段所属的文件改过。找到 `if stale`，看程序替换的是哪一条消息，另外两段还能在这条消息里读到吗？
  - 用旧版本直接回读已删除的文件会得到 `source_not_found`。再看旧结果进入下一次请求时，删除和修改分别会得到什么提示？
- [ ] **特别注意**　`messages.json` 保存当时的结果。想确认模型这一次看到的是原文还是 `source_changed`，查 `requests.jsonl` 中对应的请求。

<a id="memory"></a>

## 第二优先级　偏好确认与跨会话读取

- [ ] **[memory_review.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory_review.py) 与 [run.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/run.py)**
- [ ] **重点阅读**
  - 从 `review = MemoryReview(...)` 跟到 `propose()`。模型提议保存“每天最多走 5 公里”时，`quote` 要能在本轮用户消息里逐字找到。
  - `pending[field]` 留下新值、原话、前值和预期版本。等 `run_agent()` 返回，终端才调用 `review.ask()`。
- [ ] **重点学习**
  - 用户说“我朋友每天最多走 5 公里”。引用能对上原话，能否据此把 5 存成用户自己的上限？对照工具说明、代码检查和终端确认，看看各自能检查什么。
  - 一轮同时提出兴趣和步行上限，只同意保存兴趣。沿着 `accepted` 往下读，哪个字段会从当前任务状态里移除？
- [ ] **特别注意**　直接回车不会保存。`run.py --memory --once` 即使收到了候选，也只打印出来，不会进入逐项确认。

- [ ] **[practice.py 的 memory](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/practice.py) 与 [memory.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py)**
- [ ] **重点阅读**
  - 两次 `confirm()` 都写入用户 `u1`、行程 `hangzhou` 的同一字段。预期版本依次为 0、1，实际写入的版本依次为 1、2。
  - `current()` 先按用户、行程和有效时间筛选，按字段、生效时间倒序、版本倒序排列。每个字段用 `setdefault` 留下遇到的第一条。
- [ ] **重点学习**
  - 第一次写入后读出的 `old` 里是 8。第二次写入后，为什么 `view` 里是 5，`old` 里仍然是 8？只把行程换成 `hiking` 会读到什么？
  - 如果两次都传预期版本 0，第二次会停在哪一行？再看 `latest_revision()`，为什么按过去某一时刻读到的版本不能直接当作最新版本？
- [ ] **特别注意**　撤回会追加一条值为 `None` 的记录。先选中它，再过滤撤回项。如果先过滤掉这行，先前的 5 就可能又被选出来。

- [ ] **[build_with_memory()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/memory.py#L87) 与 [user_update()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/run.py#L22)**
- [ ] **重点阅读**
  - `current(..., include_retracted=True)` 读出偏好。新建的 `state` 先接收保存值，再用 `builder.state.values` 覆盖同名字段。
  - 读到 `copy.deepcopy` 时，分清两份副本。资料刷新处理旧检索结果，这里处理旧的 `read_memory` 结果。
- [ ] **重点学习**
  - 库里存着 5，在对话里输入 `/walk 2`。如果没有另行确认保存，当前约束里是 2，`/memory` 里仍是 5。输入 `/new` 后再问，哪一个值会回来？
  - 对照 `--remember "/walk 2"` 和 `--forget walk_km_per_day`。找到加载模型配置前的 `return`，看两条命令各自向库里写入什么值。
- [ ] **特别注意**　`practice.py memory` 用临时数据库。主程序默认使用 `workspace/preferences.sqlite`，范围是 `traveler-a` 和 `hangzhou`。

<a id="experiments"></a>

## 第三优先级　用实验确认行为边界

- [ ] **[4-1 同一个问题换一种问法](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/4-1_semantic_retrieval/run_experiment.py)**
- [ ] **重点阅读**
  - 打开 [queries.json](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/4-1_semantic_retrieval/queries.json)，对照“杭州大运河历史建筑”和“在杭州想看看以前运货做生意留下来的老地方”。先看默认的 `lexical`、`dense` 两列。
  - 顺着 [retrieval.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/retrieval.py) 的 `corpus_id` 找回原片段。再看 `hybrid`，两路各取前 10 条交给 [fusion.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/fusion.py)。`rerank` 还要把问题和每个候选配对打分。
- [ ] **重点学习**
  - 同一片段在两路分别排第 1、第 3，融合得分为 `1/61 + 1/63`。如果文件和版本相同，起止位置不同，还会合成一条吗？
  - 在 `result.json` 的 `rankings` 里对照前三条。换一种问法后，富义仓、拱宸桥或桥西街区还在吗？同时核对命中的是杭州还是苏州。
- [ ] **特别注意**　`window` 控制每路送去融合的数量，`search()` 最后按 `limit` 截取。重排只能改变进入候选池的片段顺序。

- [ ] **[4-2 回答里的依据从哪里来](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/4-2_grounded_answers/run_experiment.py)**
- [ ] **重点阅读**
  - 入口只插入 `rag`。跳到 [experience.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/experience.py) 的 `main()`，从 [questions.json](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/cases/long_guide/questions.json) 找到默认的 `east_station`。
  - `evidence()` 从最后一条用户消息开始，按工具名分别收集检索命中和成功回读。把 `experience.html` 里的回答和原文并排看。
- [ ] **重点学习**　把回答拆成出口、站名与线路、资料日期三项。每一项能在哪段工具结果中找到？如果只在指南全文中找得到，助手本轮实际读到了吗？

- [ ] **[4-3 兴趣改了，步行上限呢？](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/4-3_conversation_memory/run_experiment.py)**
- [ ] **重点阅读**
  - 在 [dialogue.json](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/cases/preference_chat/dialogue.json) 找出两次相同的提问。先确认茶文化和每天 3 公里，后来只把兴趣改为历史建筑。两次提问前都清空了哪些内容？
  - 对照 `transcript.json` 里的 `before → candidates → accepted → after`。回放时，候选与示例的 `approve` 不一致，程序会在自动保存前停止。
- [ ] **重点学习**　第二次推荐的地点可以变，步行上限应当保留。资料里没有距离时，回答能否保证当天走路不超过 3 公里？
- [ ] **特别注意**　4-3 默认用 `rerank` 和本次输出目录里的数据库。4-2、4-3 都会调用生成模型，`--replay` 也会实时生成回复。

## 不需要认真精读

- [loop.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/loop.py) 和 [registry.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/registry.py) 沿用前面的工具调用顺序。能按请求 ID 找到对应结果即可。
- [context.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/context.py) 的分轮和归档可回看第三章。本章默认总预算 32000，预留 4000，输入上限 28000。多次回读的原文也占用当前轮预算。
- [experience.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/experience.py) 的页面样式和 [prepare.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04/travel_assistant/cases/long_guide/prepare.py) 的资料准备过程可略读。先弄清页面里的每段原文来自哪条工具结果。

<a id="review"></a>

## 推荐阅读路线

```text
practice.py 的 documents、chunks、retrieve → knowledge.py 的 search、read_source
→ harness.py 的 build_input → refresh_evidence → 实验 4-2
→ practice.py 的 memory → memory.py 的 confirm、current、build_with_memory
→ memory_review.py → run.py 的确认与 /new → 实验 4-3
→ retrieval.py → fusion.py → 实验 4-1
```

