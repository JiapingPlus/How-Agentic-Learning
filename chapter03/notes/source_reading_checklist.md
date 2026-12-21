# Chapter03 Python 源码阅读清单

本章主链路

```text
run.py 创建 messages、TaskState、Archive 和 ContextBuilder
  → harness.py 组装工具，追加本轮用户消息
  → loop.py 调用 model(messages)
  → context.py 根据当前约束、完整历史和工具定义组装 view
  → model_client.py 将 view 和 tools 发给模型
  → 有工具请求，执行后将回复和工具结果留在 messages，再组装一次
  → 没有工具请求，返回正文，run.py 写入 answer.md
```

步行上限从 8 公里改为 5 公里

```text
输入 /walk 5
  → user_update() 校验数值，调用 state.confirm() 更新步行上限
  → 将“我确认将每日步行上限改为 5……”作为本轮用户消息
  → build() 在当前轮前插入最新约束，旧消息仍留在完整历史里
```

第三章沿用第二章的行动循环。看 `model(messages)` 时，多跟一步。循环交给 `model` 的是完整历史，`model` 交给 `client.complete` 的是这一次选出的 `view`。

路径默认相对于 [code/chapter03/travel_assistant/](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/)。四个实验目录与它平级。

[部署与函数速查](#base) · [第一优先级](#core) · [第二优先级](#recovery) · [第三优先级](#experiments) · [推荐阅读路线](#review)

**travel_assistant 文件协作图**

![从更新步行上限到组装输入、执行工具和回读归档](images/00-travel_assistant.svg)

**第一遍只看图的上半部。** 打开 [loop.py 第 5 行](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/loop.py#L5)，找到 `model(messages)`。再看 [harness.py 第 73 行](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/harness.py#L73)，沿着 `current → view → client.complete` 读下去。

**跟一次约束更新。** 在 `practice.py` 的 `state` 分支找出两次 `confirm`。对照 `history.json` 和 `request.json`，找一找“8 公里”还出现在哪里，哪条消息告诉模型以 5 公里为准。

<a id="base"></a>

## 部署与基础

### 运行入口

| 想看什么 | 入口 | 谁决定下一步 |
|---|---|---|
| 最短的一次输入、修改步行上限 | [practice.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/practice.py) 的 `input`、`state` | 脚本准备消息，直接调用组装器 |
| 长资料归档、按标识回读 | `budget`、`recover` | 脚本构造长历史，手动请求回读 |
| 连续修改杭州两日游 | [run.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/run.py) | 用户提出要求，模型选择工具 |
| 同一份行程换两种输入预算 | [实验 3-2](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-2_context_recovery/run_experiment.py) | 脚本给出任务，模型决定如何补齐资料 |

### 环境与开关

[项目配置](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/pyproject.toml) 支持 Python 3.12、3.13。下面的 PowerShell 命令从仓库根目录开始。阅读源码可以跳过安装。

```powershell
Set-Location code/chapter03/travel_assistant
uv sync --locked
uv run --locked python practice.py input
uv run --locked python practice.py state
uv run --locked python practice.py budget
uv run --locked python practice.py recover
```

四项练习都不调用模型。首次使用 `cl100k_base` 可能需要下载分词表。要连续修改行程，按 [.env.example](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/.env.example) 核对 `BOOK_BASE_URL`、`BOOK_API_KEY`、`BOOK_MODEL`。网页搜索另需 `TAVILY_API_KEY`。模型、搜索和地图请求可能产生费用。

```powershell
uv run --locked python run.py
```

- 首轮结束后，在“你：”后依次输入 `/walk 5`、`/budget 1200`、`/return 16:00`，每次等助手回复后再输入下一条。用 `/quit` 退出。
- `--once` 完成首轮就退出。用 `--task` 指定新任务时，跳过 [config.toml](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/config.toml) 中的默认约束。
- `/budget 1200` 改的是旅行费用。`practice.py budget --budget 6000` 设的是 token 总预算。

### 运行记录

每次启动都在 `runs/` 下新建目录。先分清练习和连续对话使用的文件名。

| 要回答的问题 | practice.py | run.py |
|---|---|---|
| 完整历史里有什么？ | `history.json` | `messages.json`，每次循环结束时重写 |
| 本次模型输入里有什么？ | `request.json`，供本地查看 | `requests.jsonl`，每次提交前追加一行 |
| 目前按哪条要求执行？ | `state.json` | `state.json`，看字段的 `value` 和 `source` |
| 预算够不够？ | `diagnostics.json` | 请求行里的 `diagnostics`，服务返回的用量另记在 `usage.jsonl` |
| 长工具原文在哪里？ | `archive/` 下的文本文件 | 同左，当前行程另看 `itinerary.md` |

## 按功能查函数

点击函数名可查看源码。

### 本地练习与连续对话

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`make_history()` L13](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/practice.py#L13) | 构造五轮读取 B.md 的记录，再追加新的用户要求 | 每轮把读取结果重复 8 次，方便观察长正文 |
| [`main()` L33](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/practice.py#L33) | 按练习阶段准备历史、状态和预算 | 调用 `build`，回读练习还会再组装一次 |
| [`main()` L44](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/run.py#L44) | 读取配置，创建状态、归档、组装器和空历史 | 在 `while True` 外初始化，后续追问沿用同一批对象 |
| [`user_update()` L22](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/run.py#L22) | 识别三条更新命令，检查数值或时间 | 调用 `confirm`，返回给模型看的用户消息，普通提问原样返回 |
| [`TaskState.__init__()` L17](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L17) | 初始化空字典 `values` | 默认任务由 `main` 填入三项约束 |
| [`TaskState.confirm()` L20](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L20) | 按字段保存最新值和来源 | 同名字段覆盖，其他字段保留 |
| [`TaskState.message()` L24](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L24) | 把当前约束和替代规则写成一条用户消息 | `build` 有状态时才插入，不写回原历史 |

### 行动循环与模型请求

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`run_agent()` L66](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/harness.py#L66) | 登记回读工具，首次加入系统消息，每次加入用户消息 | 把 `model` 和 `registry.execute` 交给循环，退出时保存历史 |
| [`assemble()` L40](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/harness.py#L40) | 组装本次工具、插件和系统提示 | 调用 `create_registry`，向 `run_agent` 提供登记表 |
| [`create_registry()` L20](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/harness.py#L20) | 新建登记表，登记搜索与行程工具 | 每次调用 `run_agent` 时重新计数 |
| [`agent_loop()` L3](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/loop.py#L3) | 追加模型回复，执行工具，按 ID 追加结果 | 没有工具请求时返回正文，否则再调 `model` |
| [`model()` L73](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/harness.py#L73) | 取工具定义、组装输入、记录请求与用量、检查回复 | 用 `current` 生成 `view`，将回复交回循环 |
| [`complete()` L75](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/model_client.py#L75) | 把消息和工具定义装入请求体 | 这里的 `messages` 形参接到的是 `view` |

### 上下文组装与归档

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`ContextBuilder.__init__()` L95](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L95) | 检查预留量，计算输入上限，加载参考分词器 | `limit` 由总预算减去预留量得到 |
| [`build()` L119](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L119) | 先检查必留部分，再从近到远尝试加入旧轮次 | 返回本次输入副本和四项诊断值 |
| [`split_turns()` L59](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L59) | 分离开头的系统消息，按用户消息分轮 | 用 `pending` 检查请求与工具结果是否配齐 |
| [`estimate()` L102](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L102) | 将消息和工具定义一起转成 JSON，再编码计数 | 必留部分、候选输入和最终输入使用同一口径 |
| [`compact()` L107](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L107) | 深拷贝旧轮次，将长工具正文换成预览和标识 | 调用 `archive.save`，保留工具请求和结果的配对关系 |
| [`Archive.__init__()` L32](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L32) | 创建归档目录 | 本次会话的读写共用该目录 |
| [`Archive.save()` L36](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L36) | 对原文计算 SHA-256，按标识保存文本 | 相同内容复用同一路径，返回标识 |
| [`Archive.register()` L54](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L54) | 登记名为 `read_archive` 的工具 | 绑定当前归档对象的 `read` 方法 |
| [`Archive.read()` L43](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L43) | 检查标识格式、文件和内容摘要 | 成功返回原始字符串，工具执行结果再交给循环 |

### 工具登记与行程回读

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`add()` L15](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/registry.py#L15) | 保存工具描述、参数规则和执行函数 | `read_archive` 也走这条登记路径 |
| [`definitions()` L21](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/registry.py#L21) | 按可见范围生成工具定义 | 同一份 `tools` 参与估算和模型请求 |
| [`execute()` L30](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/registry.py#L30) | 解析参数，校验后调用执行函数 | 把回读结果转成 JSON 字符串 |
| [`read_plan()` L32](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/plan_tools.py#L32) | 读取当前行程正文与版本 | 修改前取版本，保存后核对内容 |
| [`save_plan()` L36](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/plan_tools.py#L36) | 比较版本，匹配后写入行程 | 发生冲突时需要重读当前文件 |

### 随文实验

| 函数 | 用途 | 配合关系 |
|---|---|---|
| [`encode_text()` L186](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-1_tokenization/run_experiment.py#L186) | 记录 token ID、词表片段、原文位置和解码结果 | `measure` 用它分别编码正文和套用模板后的文本 |
| [`measure()` L198](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-1_tokenization/run_experiment.py#L198) | 比较字符数、字节数和几种编码长度 | 用 `chat_minus_body_tokens` 查看模板带来的差值 |
| [`main()` L29](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-2_context_recovery/run_experiment.py#L29) | 先完成三轮行程，再复制出两组相同起点 | 两组分别调用 `run_agent`，最后写入报告 |
| [`token_path()` L59](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-3_kv_reuse/experiment.py#L59) | 预先准备两种计算方式共用的 token 序列 | 每一步都能对齐相同位置 |
| [`forward()` L96](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-3_kv_reuse/experiment.py#L96) | 按是否使用缓存执行一次前向计算 | `run` 分别走全量重算和复用路径 |
| [`compare()` L68](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-3_kv_reuse/experiment.py#L68) | 逐项比较词表得分，另记最高分位置 | 检查误差、超出容差的数量和 `top1_equal` |
| [`messages()` L37](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-4_prefix_cache/experiment.py#L37) | 把变化的标记放在正文前或后 | 配合 `schedule` 比较重复和变化的请求 |
| [`lcp_bytes()` L43](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-4_prefix_cache/experiment.py#L43) | 计算序列化后相同前缀的字节数 | 与服务返回的命中 token 数分开记录 |
| [`extract()` L109](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-4_prefix_cache/experiment.py#L109) | 提取流式回复、结束原因和用量 | 核对命中量与未命中量之和，再计算命中比例 |

<a id="core"></a>

## 第一优先级　必须精读

- [ ] **[practice.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/practice.py)**
  - 从 `input` 和 `state` 开始，先不接模型。
- [ ] **重点阅读**
  - `history = [history[0], history[-1]]` 只留下系统消息和当前问题。
  - `state` 分支另写了四条消息，随后对同一字段先确认 8，再确认 5。
- [ ] **重点学习**
  - 把 `history.json` 和 `request.json` 的消息逐条对齐。多出来的那条放在哪里？
  - 默认预算下，`state` 练习的历史有 4 条，输入有 5 条。两条旧消息里仍能看到 8 公里。
- [ ] **特别注意**　`input_messages` 可以大于 `history_messages`。看消息数时，别漏掉组装时插入的当前约束。

- [ ] **[context.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py)**
  - 本章的核心文件。建议分三遍读。
  1. 从 [build()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L119) 的 `required` 和最后的 `view` 看哪些内容一定要保留。
  2. 回到 `split_turns()`，看一次用户提问与后面几次模型调用如何归到同一轮。
  3. 顺着 `candidate → trial → selected`，看一轮旧消息如何进入本次输入。
- [ ] **重点阅读**
  - `required = system + state + turns[-1]`。先把工具定义一起算进去，超出上限就抛出 `ContextBudgetExceeded`。
  - `reversed(turns[:-1])` 从最近的旧轮开始试。`selected = candidate + selected` 把较早的轮次放回前面。
  - `view` 最后按系统消息、选中的旧轮次、已确认约束、当前轮排列。
- [ ] **重点学习**
  - 假设有三轮旧消息，第三轮能放下，第二轮放不下。找到 `break`，判断程序还会不会试更短的第一轮。
  - 对照 `pending.update(ids)` 和 `pending.remove(call_id)`。模型一次请求两个工具，只返回一个结果时，为什么不能开始下一轮？
- [ ] **特别注意**　主案例默认总预算 12000，预留 3000，输入上限 9000。练习默认总预算 6000，预留 1500，输入上限 4500。

- [ ] **[harness.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/harness.py) 与 [loop.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/loop.py)**
- [ ] **重点阅读**
  - `run_agent()` 只在历史为空时追加系统消息，每次都追加新的用户任务。
  - `agent_loop()` 调用 `model(messages)`，内层 `model()` 每次重新取 `tools`，再调用 `builder.build(current, tools)`。
  - `client.complete(model_id, view, tools)` 使用刚组装的输入。循环把回复和工具结果追加到原来的 `messages`。
- [ ] **重点学习**
  - 用户只提了一次要求，模型先请求读行程，再根据结果回复。`build()` 会执行几次？
  - 在 `requests.jsonl` 中找到前后两行。第二次输入末尾应当能找到工具请求和带相同 ID 的结果。
- [ ] **特别注意**　当前轮的工具结果越来越长时，即使移出全部旧轮次，也可能超出输入上限。

<a id="recovery"></a>

## 第二优先级　约束更新与归档回读

- [ ] **[run.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/run.py) 与 [config.toml](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/config.toml)**
- [ ] **重点阅读**
  - `main()` 在循环外创建 `state`、`archive`、`builder` 和 `messages`。
  - `user_update()` 将 `/walk 5` 拆成命令和值，校验后调用 `state.confirm(field, confirmed, text)`。
- [ ] **重点学习**
  - 默认任务的步行上限改为 5 公里后，预算仍为 1500 元，第二天仍需在 17:00 前回到龙翔桥取行李。
  - 对比直接输入“每天最多走 5 公里”和输入 `/walk 5`。两者都会成为用户消息，只有后者会更新 `state.json`。
- [ ] **特别注意**　同一次启动可以连续追问。重新启动会新建目录，`main()` 没有从上次的 `state.json` 恢复会话。

- [ ] **[context.py 的 compact()](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L107) 与 [Archive](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/context.py#L31)**
- [ ] **重点阅读**
  - `copy.deepcopy(turn)` 先复制旧轮次。工具返回的字符串超过 500 个字符时，保存完整内容，预览只取前 200 个字符。
  - 找到 `archived`、`preview`、`archive_key` 和 `read_with`，再按标识找到 `archive/` 下的同名文本。
- [ ] **重点学习**
  - 500 和 200 按字符数计算，`estimate()` 按 token 数估算。
  - `compact()` 在检查候选输入能否放下之前执行。即使预算很宽，旧轮次的长工具正文也会先换成预览。
- [ ] **特别注意**　归档文件已经生成，候选轮次仍可能被舍弃。要确认模型有没有看到标识，查看本次请求。

- [ ] **[practice.py 的 recover](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/practice.py) 与 [registry.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/registry.py)**
- [ ] **重点阅读**
  - `marker` 从第一次组装的输入中取出 `archive_key`，`registry.execute(call)` 调用 `Archive.read()`。
  - `history.extend(...)` 同时追加回读请求和工具结果，再次调用 `build()`。
- [ ] **重点学习**
  - `read_archive` 按标识取回当时的工具原文，`read_plan` 读取现在的行程。行程改过以后，两份内容可能不同。
  - 文件缺失返回 `archive_not_found`，内容摘要不符返回 `archive_changed`。
- [ ] **特别注意**　练习将 `builder.limit` 直接调到 12000 才重新组装。回读的原文属于当前轮，不能再靠压缩旧消息保证它一定放得下。

<a id="experiments"></a>

## 第三优先级　用实验确认行为边界

- [ ] **[3-1 文本长度与 token 长度](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-1_tokenization/run_experiment.py)**
- [ ] **重点阅读**
  - 从 [samples.json](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-1_tokenization/samples.json) 选一条文本，对照 `encode_text()` 中的 `vocabulary_piece` 和 `source_span`。
  - `measure()` 分别统计原文、自动添加特殊 token 的正文和套用聊天模板后的输入。
- [ ] **重点学习**　同一句话套用模板前后相差多少 token？再回到 `estimate()`，看旅行助手还把哪些字段算了进去。

- [ ] **[3-2 多轮行程中的压缩与恢复](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-2_context_recovery/run_experiment.py)**
- [ ] **重点阅读**
  - `ROUNDS` 先查路线，再把步行上限改为 3 公里，最后要求 16:00 前回龙翔桥。
  - 两组复制同一份行程、归档、状态和历史，分别用 28000 和 12000 的输入上限完成 `FINAL`。
- [ ] **重点学习**　先核对两份行程中的距离和返回时间，再查模型是从输入、现有行程、归档还是重新查询中取得依据。
- [ ] **特别注意**　[运行实验](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-2_context_recovery/README.md)需要模型和高德服务。没有调用 `read_archive` 时，也要检查是否通过 `read_plan` 补齐了资料。

- [ ] **[3-3 KV 复用是否保持计算结果](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-3_kv_reuse/experiment.py)**
  - `token_path()` 固定输入序列，对比每一步全量重算与复用已有 KV 的结果。
  - 看 `compare()` 的 `top1_equal` 和 `allclose`。最高分对应同一个 token，其他位置的得分仍可能超出容差。

- [ ] **[3-4 共同前缀与实际缓存命中](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/3-4_prefix_cache/experiment.py)**
  - `messages()` 把标记放在长正文前后，`schedule()` 安排标记重复和变化的对照组。
  - `lcp_bytes()` 统计共同前缀的字节数。实际命中量看服务返回的 `prompt_cache_hit_tokens`，用量缺失时不能按零命中处理。

## 不需要认真精读

- [model_client.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/model_client.py) 先看 `complete()` 的参数。HTTP 错误处理和模型列表查询可略读。
- [plugins/](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/plugins/) 沿用第二章的插件。读到 `definitions()` 时，知道本次可见的工具定义也占输入预算即可。
- [experience_report.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/travel_assistant/experience_report.py) 和 [result_view.py](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03/result_view.py) 负责展示结果。实验的下载、校验和排版细节可留到复习时看。

<a id="review"></a>

## 推荐阅读路线

```text
practice.py 的 input、state → context.py 的 build、split_turns
→ harness.py 的 model → loop.py → run.py 的 user_update
→ practice.py 的 budget、recover → compact、Archive → 实验 3-2
→ 实验 3-1 → 实验 3-3、3-4
```

