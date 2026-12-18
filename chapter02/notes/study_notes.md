# 工具与执行

[第二章原文](https://datawhalechina.github.io/how-agentic/zh/#chapter02:s-chapter02-3) · 下文的文件名可点击，打开对应版本的源码。除另有标注，路径从 `code/chapter02/travel_assistant/` 算起。

为系统增加一种新能力：

- 让模型知道如何调用
- 让程序核验请求、完成操作、返回结果

在原有循环的基础上实现了行程文件的保存与回读，并展示了各类组件的组合方式。

- `loop.py` 保留行动循环
- `model_client.py` 负责模型请求
- `registry.py` 管理工具登记
- `harness.py` 负责组装各项能力

基础版把读资料、查网页、读行程、保存行程接到同一份登记表上。打开 `--mcp`，读资料改走独立进程；打开 `--maps`，增加地图工具；打开 `--skill`，可以按需读规划指南；打开 `--discovery`，由模型先查目录，再加载工具定义。它们可以组合，行动循环还是原来那一个。

**travel_assistant 文件协作图**

![travel_assistant 内部 15 个 Python 文件的调用关系](images/00-travel_assistant.svg)

**第一遍只看图的上半部。** 打开 `loop.py` 第 3–15 行，先找 `model(messages)` 和 `run_tool(call)`。再看 `harness.py` 第 74–99 行，前者取 `registry.definitions()` 后调用模型，后者对应 `registry.execute`。

**跟一次保存请求。** 在 `registry.py` 找到 `handler(**arguments)`。当工具名是 `save_plan`，就跳到 `plan_tools.py` 第 36 行。保存结果回到 `loop.py`，按 `tool_call_id` 追加到消息里。下一轮模型可以请求回读。

## 一、Harness 与运行循环

> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L40-L105) L40-105 · `assemble → run_agent`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`

### 循环与组件分工

> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L66-L105) L66-105 · `run_agent`  
> [`model_client.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L75-L83) L75-83 · `complete`

**Harness**　 围绕模型组织输入、连接工具并控制执行的运行系统

（Harness 这方面可能还是要和 learn-claude-code 学）

**Agent Loop**　 反复推进任务的核心过程

组件通过两个函数接入循环：

- `model(messages)`：根据当前消息（message）获取模型回复
- `run_tool(call)`：负责执行工具请求（call）并返回结果

### 工具执行器与登记表

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L7-L52) L7-52 · `ToolRegistry`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L74-L82) L74-82 · `model`

工具登记表 (Tool Registry)：将 **工具说明** 与 **实际函数** 集中存放在同一份工具登记表中，通过 **名称** 索引各自的用途、参数规则与执行函数。

调用模型前：程序从登记表生成工具说明

收到模型请求后：按名称查找函数并完成校验与执行

![Harness与工具登记](images/01-Harness与工具登记.svg)

### 能力接入与输入组织

> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L40-L64) L40-64 · `assemble`  
> [`run.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/run.py#L18-L56) L18-56 · `main`

**Harness**　调动工具+组织模型每次收到的信息

本章介绍的能力：

- **保存工具**　让 Agent 写入行程文件
- **MCP**　让助手调用独立服务提供的地图查询
- **Skill**　将规划方法按需送入模型输入

## 二、工具接口与调用

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L7-L60) L7-60 · `ToolRegistry`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`

### 工具的输入与结果

> [`travel_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/travel_tools.py#L6-L36) L6-36 · `read_document / search_web`  
> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L32-L59) L32-59 · `read_plan / save_plan`

循环接入：`read_document`   `search_web`

新增一个工具需要：

- 向模型提供名称、用途、参数说明
- 为执行程序准备对应的函数

清晰的工具说明：明确处理的位置、传入什么内容、什么情况下允许覆盖、修改的范围；程序需要返回清晰的结果，保留后续步骤所需的信息。

### 参数规则与执行条件

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L15-L19) L15-19 · `add`  
> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L30-L60) L30-60 · `execute / object_schema`  
> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L16-L53) L16-53 · `path_for / save_plan`

**参数要求**　用 JSON Schema 写成程序能够自动检查的规则，以约定字段、类型、取值限制。

```python
parameters = {
    "type": "object",
    "properties": { # 定义字段及其类型
        "name": {"type": "string", "minLength": 1},
    },
    "required": ["name"], # 必填字段
    "additionalProperties": False,
}
```

**执行条件**　Schema 只负责检查参数形式。参数形式符合规则时，请求也并不能直接执行。对工具自身的限制要落实在执行函数中，而不仅仅是文字说明。

![版本检查与写入](images/02-版本检查与写入.svg)

- 写入请求携带着读取版本时，执行端还要将其与文件当前版本比较，仅在两者一致时才执行保存
- 版本检查与写入需要作为一个整体受到保护，以避免文件在检查通过后、尚未写入前的间隙又被其他操作修改

### 工具登记与统一执行

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L7-L60) L7-60 · `ToolRegistry`  
> [`follow_along.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py#L1-L32) L1-32 · `登记与调用`

将工具说明、参数规则与执行函数整合到同一份登记表中。

**工具登记**　解决了请求分发给谁的问题。

> 工具登记是这三个方法，还是指建立 `ToolRegistry`？

**解答**　`registry = ToolRegistry()` 是先建一张空表。往表里添一项的动作才叫登记，即 `registry.add(...)`。另外两个方法用的是已经登记好的内容。按下面的餐厅类比，先有菜单系统，再录入一道菜，之后才有看菜单和点菜。

![登记表三个方法与餐厅类比](images/03-登记表三个方法与餐厅类比.png)

顺着图读一次就好。图中的回路表示继续处理下一轮请求，运行中不会因为查了一次资料就重建登记表。

![工具登记与执行流程](images/04-工具登记与执行流程.png)

**教程示意代码**　`parse_call`、`validate`、`serialize` 在项目里分别对应取字段并解析 JSON、校验参数和 `json.dumps`。

```python
# 统一处理返回的调用请求
# execute()先解析参数并检查必填项与数据类型，校验通过后再调用对应的函数

def execute(self, call):
    # 核对调用预算
    if self.calls >= self.max_tools:
        raise RuntimeError("已达到调用上限")
    self.calls += 1

    # 校验请求并调用对应函数
    try:
        name, arguments = parse_call(call)
        _, schema, handler = self.tools[name] # 未登记的名字会报错

        # 函数继续检查路径（是否越界）、版本（是否一致）等条件
        validate(arguments, schema)
        result = handler(**arguments)
    except InvalidRequest:
        result = error("请按工具说明修正名称或参数")
    except Exception:
        result = error("执行失败，请检查连接或回读结果")
    return serialize(result) # 返回结果，供模型继续判断

# 尚未针对不同失败类型制定专门的恢复策略
```

> 操作执行完毕，是指 `execute()` 校验通过后调用了对应函数、得到结果吗？

**解答**　成功时是这样。具体业务由 `handler(**arguments)` 完成。`execute()` 还会把结果记进 `events`，序列化后返回。参数校验失败也可以得到一条错误反馈，这时业务函数根本没有运行。工具总预算耗尽则直接抛异常。

接下来由 `agent_loop` 将结果与原请求准确对应起来，使下一轮模型清楚刚才发生了什么。

### 请求与结果的关联

> [`follow_along.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py#L16-L32) L16-32 · `call`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L80-L94) L80-94 · `回复检查`  
> [`model_client.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/model_client.py#L75-L83) L75-83 · `complete`

```python
# 工具请求样式
call = {
    "id": "call_read_1", # 唯一标识本次调用
    "type": "function",
    "function": {
        "name": "read_document", # 指向登记表中的工具
        "arguments": "{\"name\":\"A.md\"}" # arguments：待解析的JSON字符串
    }
}

# 执行请求后，程序将结果封装为一条tool消息
result = registry.execute(call) # registry：已完成工具登记的执行器 call：请求
reply = {
    "role": "tool",
    "tool_call_id": call["id"], # 对应原请求的id
    "content": result, # 保存实际的读取结果或错误信息
}
```

![读取请求与反馈](images/05-读取请求与反馈.svg)

执行器必须在收到完整请求后再进行校验与执行。

程序先获取完整的模型回复，确认输出未因长度限制被截断，再解析工具参数。

本章 `complete()` 设置了 `stream=False`。如果改为流式输出，要等函数名称和参数全部收齐后再触发执行。

### 执行状态与有效反馈

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L30-L52) L30-52 · `execute`  
> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L36-L53) L36-53 · `save_plan`

工具反馈：要如实传达已确认事实。能确认的可能只是“参数被拒绝”，也可能是“拿不到执行结果”

- 读取成功时返回正文
- 路径被拒绝时，当前执行器对模型统一提示名称、参数或目标无效
- 版本冲突时重新读取

```json
{
  "ok": false,
  "error": "version_conflict",
  "message": "行程已变化，请重新读取后修改。"
}
```

反馈要围绕调用方接下来需要采取的行动来设计，也要说明结果覆盖的范围。

## 三、工具执行与恢复

> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L11-L59) L11-59 · `register_plan_tools`  
> [`follow_along.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py#L38-L61) L38-61 · `invoke`

完成一次文件交付，要把准备保存的行程与实际文件核对。

**过程**　先读行程版本 → 模型在 `save_plan` 请求中提供正文和预期版本 → 执行器调用保存函数 → 再请求 `read_plan` 核对正文。

`answer.md` 是最终答复，`itinerary.md` 是工具写出的行程。两份文件可以写得不一样。保存后回读是提示词中的要求，循环不会自动替模型完成。

**执行路线**　工具登记 → 参数校验 → 检查执行条件 → 实际操作 → 结果反馈

### 保存与回读行程

> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L11-L59) L11-59 · `register_plan_tools`  
> [`follow_along.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/follow_along.py#L46-L61) L46-61 · `before → saved → after`

**教程示意代码**

```python
# 保存行程
def save_plan(name, text, expected_version):
    path = allowed_path(name)                # 只允许本次任务的行程文件
    with plan_lock:
        # snapshot(): 根据文件正文计算一个内容标识（即哈希值）作为版本：内容相同，标识就相同
        current = snapshot(path)
        if current["version"] != expected_version:
            return error("version_conflict")

        # 先完整生成临时文件
        temporary = write_temp(path, text)
        # 再替换目标文件
        replace(temporary, path)
        return snapshot(path)

# 读取行程
def read_plan(name):
    with plan_lock:
        # 不存在时返回空内容与 missing 版本
        return snapshot(allowed_path(name))
```

**对照源码**　上面用 `allowed_path` 代表 `path_for`。真实的 `save_plan` 成功后只返回 `ok`、`name` 和新 `version`，正文要再调 `read_plan` 才能看到。`missing` 表示文件不存在，空文件也有自己的哈希值。

### 接回循环与运行

> [`chapter01/travel_assistant/main.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter01/travel_assistant/main.py#L129-L188) L129-188 · `run_tool / agent_loop / main`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L20-L105) L20-105 · `create_registry / assemble / run_agent`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`

接回行动循环，由模型根据任务自主选择操作。

> 哪一部分登记搜索与行程工具，哪一部分接入资料读取？`register_search` 是搜索已经登记的工具吗？`register_documents` 是把登记表保存为文件吗？

**教程示意代码**

```python
def create_registry():
    registry = ToolRegistry()
    register_search(registry, max_searches=4)
    register_plan_tools(registry)
    return registry

registry = create_registry()
register_documents(registry)

# model 调用时提供 registry.definitions()
agent_loop(messages, model, registry.execute)
```

**对照教程和项目**　教程把几行代码缩成了一个函数名，源码里要按功能找。

| 教程里的写法 | 实际代码 | 做了什么 |
| --- | --- | --- |
| `ToolRegistry()` | `create_registry` 第 21 行 | 创建本次运行用的空表 |
| `register_search(...)` | 第 24–34 行的 `search` 和 `registry.add("search_web", ...)` | 登记网页搜索工具，真正查询要等模型请求 |
| `register_plan_tools(...)` | 第 35 行调用 `plan_tools.py` | 登记 `read_plan` 和 `save_plan` |
| `register_documents(...)` | `assemble` 第 48–53 行 | 登记本地读取函数，或接入 MCP 资料服务。登记表留在内存里 |

> 第一版和第二版的 `agent_loop` 改了哪里？原来的执行函数是什么？

**第一章**　`main.py` 里有两个容易混淆的名字。外层的 `run_tool` 用 `if/elif` 分发，内层的 `tools` 帮它带上搜索客户端和计数器。下面摘出调用处，省略中间的目录创建和异常处理。

```python
def model(current_messages):
    return call_model(current_messages, config)

def tools(call):
    return run_tool(call, search_client, counts)

answer = agent_loop(messages, model, tools)
```

**第二章**　`harness.py` 在每轮 `model(current)` 里取工具说明，在 `run_agent` 里把登记表的执行方法传给循环。下面摘自这两处。

```python
# model(current) 内，省略日志和回复校验
tools = registry.definitions()
_, response = client.complete(model_id, current, tools)

# run_agent 内
answer = await asyncio.to_thread(
    agent_loop, messages, model, registry.execute, config["max_calls"],
)
```

**两章共用的循环逻辑**　第三个形参都叫 `run_tool`，函数体里执行的仍是同一句 `result = run_tool(call)`。把第三个实参代进去就清楚了。

```text
第一章   run_tool(call) → tools(call) → main.run_tool(call, search_client, counts)
第二章   run_tool(call) → registry.execute(call) → handler(**arguments)
两章     结果 → 追加带 tool_call_id 的 tool 消息 → 下一轮 model(messages)
```

第一章的模型请求带固定的 `TOOLS`。第二章每轮重新取 `definitions()`，所以刚加载的工具可以在下一轮出现。`asyncio.to_thread` 让同步循环在工作线程运行，MCP 会话所在的事件循环还能继续处理请求。

### 校验条件与实际更新

> [`2-1_validation_update/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-1_validation_update/run_experiment.py#L15-L50) L15-50 · `main`  
> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L30-L52) L30-52 · `execute`  
> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L36-L53) L36-53 · `save_plan`

**实验 2-1：参数检查与版本冲突**

> “依次提交格式错误的正文、依据旧版本的修改，以及重新读取后合并的新安排”是什么意思？

**按脚本走一遍**　把文件的内容哈希简写成 v1、v2、v3。这里的 16:00 来自实验，与默认旅行任务的 17:00 不同。

| 谁提交了什么 | 带的版本 | 文件里的内容 |
| --- | --- | --- |
| 首次保存 | `missing` | v1　上午参观，下午散步。 |
| 我把 `text` 写成数字 42 | v1 | 格式不对，没进保存函数。仍是 v1 |
| 另一方先加上返程要求 | v1 | v2　上午参观，16:00 前返程。 |
| 我按旧计划提交“下午改为室内活动。” | v1 | 当前是 v2，拒绝覆盖，返程要求还在 |
| 我重新读到 v2，合并后再保存 | v2 | v3　上午参观，下午改为室内活动，16:00 前返程。 |

脚本直接用第一次保存返回的 `first["version"]` 作为旧版本。另一方的操作也是脚本顺序模拟的。最后一句合并好的正文是脚本写的，保存函数只检查版本。

对应的readme内容：

- 将行程正文故意传入数值，观察参数格式校验直接拒绝请求且原文件未受影响。
- 先读取文件获得旧版本，再模拟另一项操作提前写入返程要求，随后携带旧版本提交修改，观察参数虽合法但版本校验仍拒绝覆盖。
- 重新读取最新内容，将自己的修改与既有返程要求合并后再提交保存。

### 根据错误选择下一步

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L30-L52) L30-52 · `execute`  
> [`2-2_result_recovery/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py#L15-L46) L15-46 · `main`

工具执行未能得到预期结果时，首先要准确辨别原因。

| 收到的反馈 | 可以确定什么 | 下一步 |
| --- | --- | --- |
| 参数不符合规则 | 业务函数还没执行 | 修正字段、类型或取值 |
| `version_conflict` | 这次写入被拒绝 | 读最新正文和版本，保留对方修改再提交 |
| 只读查询服务暂时不可用 | 这次没拿到资料 | 在预算内退避重试，仍失败就标明待确认 |
| 保存请求超时 | 写入结果未知 | 先回读，比较正文，再决定是否重试 |
| 保存成功但漏了一天 | 文件已写入，方案不完整 | 补齐方案，按最新版本保存并回读 |

超时反馈相同，对应的实际状态可能不同。

![未知结果与恢复](images/06-未知结果与恢复.svg)

### 幂等与操作身份

> [`2-2_result_recovery/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py#L24-L42) L24-42 · `lose_first_reply / invoke`  
> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L24-L53) L24-53 · `snapshot / save_plan`

**幂等性**　重复执行与执行一次会产生相同的预期效果。

**幂等键**　针对不适合重复执行的操作，让执行端识别出同一个逻辑请求，并直接返回此前保存的结果。

> “在多次重试之间持续代表同一操作身份”，等于进行去重记录？

**解答**　可以这么理解。假设要为同一份申请创建一张工单，第一次请求的调用 ID 是 `call_1`，业务上给它一个键 `ticket-A`。反馈丢了，模型又发起一次调用，ID 变成 `call_2`。只要还是补交原来那张工单，就沿用 `ticket-A`。如果确实要再开一张，哪怕描述完全相同，也要换一个键。

> 可以将修改操作与去重记录放入同一事务中提交，这样总结对吗？

**对。** 前提是两者能参加同一个事务。执行端要原子地认领键、核对请求内容、记录结果。否则业务已成功，去重记录却没留下，重试仍可能重复执行。外部服务的操作不能仅靠本地数据库事务一起提交。

**实验 2-2　未知结果与回读恢复**

```text
第一次提交 expected_version="missing"
  → lose_first_reply 先真正保存“第二天 16:00 前返程。”
  → 恢复原保存函数，再主动抛 TimeoutError
  → execute 返回失败消息，但文件已经存在
原参数重试 → missing 与现有版本不符 → version_conflict
回读文件   → 正文与预期相同 → 不需要再写
```

这里故意重试一次来展示后果。实验用的是版本检查和回读，没有实现幂等键。版本回答“我依据的内容还一样吗”，幂等键回答“这件事以前处理过吗”。

> “工具调用的输入、执行与恢复边界”具体指什么？

- **输入**　调用者可以传什么？比如正文必须是字符串，文件名只能是 `itinerary.md`。
- **执行**　现在能不能写？版本是否匹配？替换文件后，磁盘内容已经改变。
- **恢复**　反馈丢了还能查到什么？回读可确认当前正文是否符合预期，单凭正文不能证明是哪次请求写的。

## 四、MCP 与能力接入

> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L47-L63) L47-63 · `assemble`  
> [`plugins/mcp_bridge.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py#L10-L45) L10-45 · `document_service`

### MCP 与统一接入

> [`plugins/mcp_bridge.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py#L10-L45) L10-45 · `document_service`  
> [`plugins/maps.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L38-L58) L38-58 · `map_service`

**MCP**　一种连接 AI 应用与外部能力、数据的开放协议；MCP：让应用程序将请求转发给另一个程序执行并取回结果

- 减少了重复编写连接与消息解析代码的工作量
- 统一了接入外部功能/服务的 **接入方式**
    - 约定应用如何发现服务提供的能力
    - 按什么格式发起请求
    - 如何获取返回结果

例：地图服务商可以通过 MCP 发布路线查询工具，支持 MCP 的助手便能用统一的通信方式获取工具说明并直接调用

MCP服务可以对外提供三类内容：

- 工具（Tools）：可供请求执行的操作
- 资源（Resources）：可供读取的数据
- 提示模板（Prompts）：可复用的消息模板

> 这里发起请求的主语是什么，应用吗？模型？Agent？

**解答**　模型在回复里提出工具请求，宿主程序检查并分发，真正把 MCP 请求发给服务端的是宿主里的客户端。比如 `--check` 没有调用模型，程序也能直接构造请求去查龙翔桥。

```text
宿主程序（旅行助手）
  ├─ 模型提出调用意图 → 登记表检查请求 → MCP 客户端
  └─ 实验脚本构造请求 → 登记表检查请求 → MCP 客户端
                                         ↓
MCP 服务端可提供
  ├─ Tools       可执行的操作，例如读取资料、查步行路线
  ├─ Resources   可读取的数据，例如一份公开的地点资料
  └─ Prompts     可复用的消息模板，例如路线核对模板
```

本章只接入 Tools。资料虽然是数据，项目把“读取资料”发布成了工具。

如何沿着现有工作循环接入Tools：先将资料读取封装为可调用工具，再接入地图服务。

### 通信结构与服务封装

> [`plugins/documents_server.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/documents_server.py#L8-L20) L8-20 · `read_document`  
> [`travel_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/travel_tools.py#L6-L20) L6-20 · `read_document`  
> [`plugins/mcp_bridge.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py#L10-L45) L10-45 · `document_service`

![MCP资料服务接入](images/07-MCP资料服务接入.svg)

**宿主**　负责模型调用、工具可见范围与结果组织

**客户端**　在 Agent 内部，负责 MCP 协议通信的组件

**服务端**　独立提供能力的程序；负责依据收到的调用参数处理请求

连接与使用的两个阶段：

- 获取工具定义并完成登记 - 让模型知道哪些工具可用
- 在运行时依据模型请求执行对工具的调用 - 真正触发工具（如资料读取）

**教程示意代码**

```python
# MCP Python SDK封装了协议通信的底层实现
# SDK实现了协议流程通信
# 其中的FastMCP可以直接将普通函数发布为服务工具
server = FastMCP("travel-documents")

# 通过装饰器将其登记为服务端工具
# @server.tool()：自动依据函数的类型标注与文档说明生成工具定义

@server.tool()
def read_document(name: str) -> dict:
    """按相对路径读取允许访问的旅行资料。"""
    # 调用原有的资料读取函数
    return read_local(name)
```

> SDK 是什么？为什么一个装饰器就能把普通函数变成服务工具？

**解答**　SDK 是供开发者调用的一套现成代码。本章用到服务端的 `FastMCP` 和客户端的 `ClientSession`。你写 Python 函数，SDK 帮忙处理协议消息。

- `@server.tool()` 在定义函数时向服务端登记它，这一步还没读文件。
- 函数名 `read_document` 作为工具名，三引号里的说明作为描述。`name: str` 且没有默认值，表示需要一个名为 `name` 的字符串参数。
- 客户端后来请求读取 A.md 时，才进入函数体。项目中的 `read_local_document` 是 `travel_tools.read_document` 的导入别名，路径检查仍在原函数里。

这里有两次登记。服务端登记“我提供什么”，助手的 `registry.add` 登记“本次让模型用什么，以及怎样把请求送过去”。

### 服务工具的登记与接入

> [`plugins/mcp_bridge.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py#L10-L45) L10-45 · `document_service / read_remote`  
> [`plugins/maps.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L38-L58) L38-58 · `分页`  
> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L15-L19) L15-19 · `add`

服务进程启动后，客户端：

- 初始化会话
- 确认双方支持的协议版本与能力
- 请求工具清单

（登记进去的执行入口不再调用本地函数，而是经由客户端向服务器发起调用）

**教程示意代码**

```python
with start_document_server() as transport:
    with connect_mcp(transport) as session:
        session.initialize()
        for tool in list_all_tools(session):  # 汇集工具列表的各页结果
            registry.add(tool.name, tool.description, tool.inputSchema,
                         remote_handler(session, tool.name))
        agent_loop(messages, model, registry.execute)  # 调用期间保持会话打开

# 离开连接范围后，释放会话与服务进程
```

> 为什么叫 `tools/list`？具体的规定形式是什么？

**解答**　它是 [MCP 工具规范](https://modelcontextprotocol.io/specification/2025-06-18/server/tools) 约定的 JSON-RPC 方法名，出现在消息的 `method` 字段里。斜杠是名字的一部分。本地资料服务走标准输入输出，也使用同样的名字。

| 目的 | 协议中的方法名 | Python 客户端写法 |
| --- | --- | --- |
| 查有哪些工具 | `tools/list` | `await session.list_tools()` |
| 执行其中一个 | `tools/call` | `await session.call_tool(name, arguments)` |

下面两条是独立的请求示例，省略会话初始化。`id` 在这一层配对协议请求与响应，跟模型消息里的 `tool_call_id` 分开使用。

```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
```

```json
{
    "jsonrpc": "2.0",
    "id": 2,
    "method": "tools/call",
    "params": {"name": "read_document", "arguments": {"name": "A.md"}}
}
```

教程里的 `list_all_tools` 是示意写法。本地资料服务只取一次清单，找到 `read_document`。地图服务才在 `while True` 中用 `nextCursor` 翻页。`registry.add` 把会话包装成执行入口，模型下一轮还可能用它，所以不能在拿到清单后就关闭会话。

### 接入地图服务

> [`plugins/maps.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L12-L58) L12-58 · `register_remote / map_service`  
> [`route_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/route_experiment.py#L21-L72) L21-72 · `check / main`  
> [`2-3_mcp_connection/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-3_mcp_connection/run_experiment.py#L1-L6) L1-6 · `route`

> 什么叫通过 HTTP 建立连接？是使用 API Key 吗？

**解答**　资料服务由本机启动子进程，用标准输入输出传消息。高德服务已经在远端运行，`streamablehttp_client(url)` 通过 HTTPS 收发消息。Key 用来标识和验证调用方，HTTP 负责传输，MCP 规定消息内容。项目在构造 URL 时加入 Key，所以不要直接打印这个地址。

**教程示意代码**

```python
with connect_map_service(config) as session:
    session.initialize()
    for tool in list_all_tools(session):     # 继续读取，直到没有下一页
        if tool.name in required_map_tools:
            register_remote(registry, session, tool)
    agent_loop(messages, model, registry.execute)      # 路线结果仍交回原循环
```

> 这里没有出现 `session.call_tool`，它到底是在哪里调用的？

**先读 `map_service`，再回到文件上半段读 `register_remote`。** 关键是 `handler(tool.name)` 只返回一个函数，等模型选中这个工具才执行它。用查龙翔桥做例子：

```text
启动时登记                                      plugins/maps.py
map_service → initialize → list_tools 逐页读取       L38–58
  → register_remote 核对四个需要的工具               L12–35
  → handler("maps_text_search") 返回 invoke
  → registry.add(..., invoke) 把函数存起来，此时没查地点

实际查询时
模型提出 maps_text_search，或 check() 手写同样的请求
  → registry.execute 解析并校验参数
  → 调用先前存好的 invoke(keywords="龙翔桥", city="杭州")
  → session.call_tool(name, arguments)             L16
  → 高德返回结果 → invoke 整理 data → execute 返回 JSON 字符串
  → 正常循环追加 tool 消息；check() 则直接打印结果
```

```python
# plugins/maps.py，摘录自两个不同位置
# ① register_remote 登记工具
registry.add(tool.name, tool.description or tool.name, tool.inputSchema, handler(tool.name))

# ② invoke 真正被调用时，才把协程交给 MCP 所在的事件循环
future = asyncio.run_coroutine_threadsafe(session.call_tool(name, arguments), loop)
```

教程在循环内逐个登记，项目则先收齐定义，再调用一次 `register_remote(registry, session, definitions)`。`handler(name)` 记住工具名，`invoke(**arguments)` 等到执行时才拿到参数。这样所有地图工具都能通过同一个 `registry.execute` 入口调用。

**实验 2-3**　通过 MCP 查询真实路线

先查地点，确认 POI 和坐标，再核对龙翔桥地铁站 → 断桥残雪 → 平湖秋月这两段步行距离和时间。`--check` 只试查一个地点。完整实验打开 `maps`，关闭本地资料 `mcp`。

## 五、Agent Skills 与能力组织

> [`plugins/skill.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skill.py#L7-L17) L7-17 · `register_skill`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L40-L45) L40-45 · `assemble`

### 工具与操作指导

> [`plugins/skill.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skill.py#L7-L17) L7-17 · `register_skill`  
> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L32-L59) L32-59 · `read_plan / save_plan`

**Agent Skill**　一种用于组织任务指导与配套资源的开放格式

一个 Skill 表现为一个独立目录，核心文件 `SKILL.md` 说明它适用于什么任务、应当按怎样的步骤处理，目录中还可以附带脚本、参考资料与模板。

→ 将完成一类任务的方法沉淀为可读材料，在加载时送入模型上下文。

使用 Skill 可以将某类任务的处理方法独立存放，需要时再读取。

**MCP**　解决外部服务如何连接

**Skill**　解决获得能力后如何组织使用

### 渐进式加载与实际采用

> [`plugins/skill.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skill.py#L7-L17) L7-17 · `load_skill`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L40-L45) L40-45 · `assemble`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`

**渐进式加载**　控制信息何时进入上下文

![Skill加载与采用](images/08-Skill加载与采用.svg)

项目中的指南见 [`plugins/skills/travel-plan/SKILL.md`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skills/travel-plan/SKILL.md)。实际的 `load_skill(name)` 定义在 `register_skill` 里面，只接受 `travel-plan`。

**教程示意代码**

```python
def register_skill(registry):
    registry.add("load_skill", description, schema, load_skill)
    return skill_summary                     # 先只提供名称与用途

def load_skill():
    return read_text("travel-plan/SKILL.md")  # 完整指导作为工具结果返回
```

`register_skill` 返回一句简短的用途说明，由 Harness 加入系统消息。

当模型判断需要这份指导时，可以发起 `load_skill` 请求，执行器读取文件后，完整正文便作为工具结果进入下一轮输入。

### 组合能力与运行

> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L40-L105) L40-105 · `assemble / run_agent`  
> [`run.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/run.py#L18-L61) L18-61 · `main`  
> [`route_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/route_experiment.py#L32-L72) L32-72 · `main`  
> [`2-4_skill_adoption/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-4_skill_adoption/run_experiment.py#L1-L6) L1-6 · `skill`

`harness.py` 中的 `assemble` 负责统一组装需要的能力（比如文件工具、MCP服务、Skill）。所有组件共用一个循环。

**教程示意代码**

```python
with managed_connections() as connections:
    registry = create_registry()
    if config.skill: # 补充任务方法指导
        add_system_hint(register_skill(registry))
    if config.mcp: # 替换本地读取入口
        connect_documents(connections, registry)
    else:
        register_documents(registry)

    if config.maps: # 新增地点与路线工具
        connect_maps(connections, registry)

    agent_loop(messages, model, registry.execute)  # 所有能力共用一个循环
# 任务结束，统一释放打开的连接
```

循环的第三个实参由第一章的 `tools` 换成 `registry.execute`。

`run.py` 负责读取配置并启动完整助手，`assemble` 所建立的外部连接会在任务结束后统一释放。

**实验 2-4**

对比有无 Skill 的条件下模型是否按要求给出结果。两组都用 3 公里的步行限制。先查有没有成功调用 `load_skill`，再查超限后是否保留龙翔桥和断桥、重新查询并给出改前改后对照。

## 六、工具选择与组合

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L21-L52) L21-52 · `definitions / execute`  
> [`plugins/discovery.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/discovery.py#L4-L23) L4-23 · `register_discovery`

一次工具调用应当封装多大范围的操作（模型在何处介入判断）

每轮调用应当向模型展示哪些工具

### 操作拆分与组合

> [`plugins/maps.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/maps.py#L9-L35) L9-35 · `register_remote`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`

根据任务具体情况决定工具是拆分还是合并；这取决于步骤之间是否需要模型介入判断。

拆分：拆分为数个独立工具时，模型有机会在两步之间灵活调整。

组合：让模型生成包含工具调用、数据筛选与计算逻辑的代码，交由受控环境执行后返回必要结果，从而减少大量中间数据反复进入上下文。

本章实际把地点搜索、详情和步行规划拆开，让模型有机会在同名地点之间作选择。上面的受控代码执行是另一种设计思路，本项目没有提供这样的执行器。

### 全量提供与按需发现

> [`plugins/discovery.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/discovery.py#L4-L23) L4-23 · `discover_tools`  
> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L21-L52) L21-52 · `definitions / execute`  
> [`route_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/route_experiment.py#L32-L72) L32-72 · `main`  
> [`2-5_tool_visibility/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-5_tool_visibility/run_experiment.py#L1-L6) L1-6 · `discovery`

工具发现机制：

- 工具数量较少时：每次调用时向模型提供全部工具定义
- 工具较多，完整说明会占用大量上下文空间时：先列出名称与简短用途，待模型选定后再加载详细参数

**教程示意代码**

```python
visible = {"discover_tools"}            # 记录已加载的工具名称

# 负责管理加载过程
def discover_tools(names=None):
    if not names:
        return tool_catalog()           # 先返回名称与用途
    visible.update(check_names(names))
    # definitions()：向模型返回这些工具的完整定义
    return definitions(names)           # 再提供所选工具的完整定义

# 调用模型时只提供已加载定义；执行时也检查工具是否已加载。
```

调用 `discover_tools` 时，不传工具名则返回全量名称与用途目录，传入名称列表则将其加入 `visible` 并返回对应的完整定义。

实验2-5：对同一个地图路线任务，分别提供全部工具定义和按需发现入口。

观察第二组模型自行选择的工具，并比较两组模型返回的结果。两组都启用 Skill。对比 `requests.jsonl` 的工具定义、`messages.json` 的发现请求和 `usage.jsonl` 的累计用量。只查目录不会扩大可见范围，传入名称后才会更新 `visible`。

## 七、总结

> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L20-L105) L20-105 · `create_registry / assemble / run_agent`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`

> Harness 主要就是工具相关知识吗？

工具是这章的重点。Harness 还负责准备系统提示和用户任务、组织每轮输入、控制预算、保持连接、保存运行记录。可以顺着 `run_agent → assemble → agent_loop` 再看一遍。

**Harness**　将模型、工具与执行环境有机地连接在一起

- 工具说明
- 工具登记表
- 工具执行端、执行结果、如何建立工具执行的可靠性

**MCP**　提供标准化的外部能力接入方式

**Skill**　提供了可复用的任务组织方法

## 八、思考题

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L7-L52) L7-52 · `工具执行`  
> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L11-L59) L11-59 · `文件读写`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L40-L105) L40-105 · `组件组装`

### 1. 工具执行器可以用条件分支或登记表选择函数。新增一个工具时，需要提供哪些信息？为什么不必修改 `agent_loop`？

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L15-L52) L15-52 · `add / definitions / execute`  
> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `agent_loop`

**我的初答**

需要提供工具名称name、简短的介绍description、参数形式设置parameters，以及工具名称对应的执行函数function。

因为新增的工具存放在工具登记表中，需要调用时被loop内的函数获取、执行，工具不需要进入agent_loop。选择不同工具，在循环中的实现流程是一样的。

**补充 · 正确，补充函数名**

你列的四项齐了。源码把执行函数叫 `handler`。名称、描述和参数规则由 `definitions()` 提供给模型，函数留在本地。模型选中工具后，`execute` 按名称取出规则和函数，校验后调用。循环只负责把请求交给 `run_tool`，把结果追加到消息里。只要接口不变，增加一种工具就沿用这套流程。

### 2. `{"name": "../.env"}` 能通过非空字符串检查，为什么仍应被读取工具拒绝？参数规则与实际执行条件分别在哪里检查？

> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L15-L19) L15-19 · `add`  
> [`registry.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/registry.py#L30-L52) L30-52 · `execute`  
> [`travel_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/travel_tools.py#L6-L20) L6-20 · `read_document`

**我的初答**

因为它实际上让Agent访问了它没有权限访问的文件。

参数规则在工具登记表时查看，实际执行条件还要看执行结果的实际情况，对比来检查。

**订正 · 拒绝的原因对，检查时机要改**

`../.env` 是非空字符串，符合这条 Schema。`add` 检查的是规则本身；每次请求的实参在 `execute` 里由校验器检查。随后 `read_document` 解析真实路径，发现它越过了 `documents/`，在读取正文之前就拒绝。即使操作系统允许访问，本工具也只允许读资料目录。

### 3. `tool_call_id` 和幂等键分别解决什么问题？一次操作的重试为什么不应只靠工具名称识别？

> [`loop.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/loop.py#L3-L15) L3-15 · `tool_call_id`  
> [`2-2_result_recovery/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py#L24-L42) L24-42 · `重试与回读`

**我的初答**

tool_call_id解决在多次调用同一个工具，对不同调用轮次进行分辨的问题。

幂等键让重复执行得到的结果与执行一次得到的结果相同。

一次操作的重试不应只靠工具名称识别，还应当检查tool_call_id。

**订正 · 需要区分一次调用和同一件事**

`tool_call_id` 让一条反馈准确对应一条请求，同一轮也可能有两次同名调用，例如读 A.md、读 B.md。工具名只能说明做哪类操作。重试可能得到新的调用 ID，不能靠它去重。调用方为同一业务操作沿用幂等键，执行端保存并核对该键及请求内容，才能识别重试并复用先前结果。本章保存工具没有实现这套记录。

### 4. 使用 MCP 后，资料读取函数和模型调用之间增加了哪些环节？为什么连接应保持到行动循环结束？

> [`plugins/mcp_bridge.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/mcp_bridge.py#L10-L45) L10-45 · `document_service`  
> [`plugins/documents_server.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/documents_server.py#L14-L20) L14-20 · `read_document`  
> [`harness.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/harness.py#L47-L64) L47-64 · `AsyncExitStack`

**我的初答**

增加了统一调用的接口这个环节。模型调用接口，接口对接资料读取函数。

**补充 · 方向正确，补齐两段流程**

准备时，宿主启动资料服务，客户端初始化会话、取回工具定义，登记表把 `read_document` 绑定到 `read_remote`。运行时，模型提出请求，执行器校验，客户端经 stdio 调用子进程中的工具，服务端复用本地读取函数。结果经会话返回，再作为工具消息交给模型。登记表保存的函数仍依赖这个会话，后续轮次还可能读 B.md，所以要等循环结束再释放连接。

### 5. 在消息中找到 Skill 正文，能否说明模型已经采用其中的方法？还应检查哪些工具请求和产物？

> [`plugins/skill.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plugins/skill.py#L7-L17) L7-17 · `load_skill`  
> [`route_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/route_experiment.py#L32-L72) L32-72 · `skill 对照组`  
> [`2-4_skill_adoption/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-4_skill_adoption/run_experiment.py#L1-L6) L1-6 · `入口`

**我的初答**

不能完全说明。

还应当检查结果产物，看结果是否符合要求。

**补充 · 正确，补充过程证据**

找到指南正文说明加载成功。检查下一轮 `requests.jsonl` 可确认正文是否送进模型。再在 `messages.json` 中查地点和步行路线请求、返回距离、超限后的重新查询、保存与回读。最后对照 `itinerary.md`，看是否保留指定地点、分段数据、改前改后方案和来源。结果符合要求能支持“行为符合指南”，单次运行还不能证明一定是 Skill 导致的。

### 6. 行程保存返回版本冲突，与保存请求超时有什么不同？两种情况下，下一步分别需要获取什么信息？

> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L36-L53) L36-53 · `save_plan`  
> [`2-2_result_recovery/run_experiment.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/2-2_result_recovery/run_experiment.py#L24-L42) L24-42 · `lose_first_reply`

**我的初答**

返回版本冲突：要重新读取最新内容

保存请求超时：服务暂时不可用，适合稍后重试。可以逐步拉长重试间隔，并让不同客户端的等待时间略有错开，避免大量请求在同一时刻集中重试。

**订正 · 冲突判断正确，超时处理需要订正**

冲突表示本次写入没有执行，要取得最新正文和版本，保留已有修改后再提交。超时只表示没及时收到反馈，先查文件是否存在、正文是否达到目标以及当前版本。已经写好就停止；内容不同要先核对是否有其他修改。确认仍需要写入且可以安全重试时，再用你提到的退避和随机错开策略。

### 7. `plan_tools.py` 的进程内锁与临时文件替换各自解决什么问题？为什么不能据此认为多个进程之间已经具备事务保证？

> [`plan_tools.py`](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02/travel_assistant/plan_tools.py#L11-L53) L11-53 · `lock / save_plan`

**我的初答**

进程内锁解决：有可能在得到结果与写入文件的间隙被其他工具/程序干扰的问题。（以防同一进程中的其他保存调用插入这两步之间）

临时文件替换解决：保护当前进程内的并发调用；能够避免普通写入中断时留下残缺内容。

**订正 · 理解了写入间隙和残缺文件，两者的分工要分开**

同一次注册创建的锁，把读取当前版本、比较和替换放进同一临界区，防止共用这把锁的调用插进来。临时文件先接收完整正文，再用 `os.replace` 替换目标，避免读者看到写了一半的文件。两个进程各有一把锁，可能都读到 v1、都通过检查，后一次替换覆盖前一次。即使每次替换都是原子的，整个检查和写入仍没有跨进程事务保证。
