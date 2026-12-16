# Chapter 01 学习笔记与任务

## 旅行助手 main_zh.py 复习笔记 · 2026-12-16

![旅行助手 main.py 调用流程，包含模型调用、工具执行与消息写回](images/main-flow.svg)

[高清 PNG](images/main-flow.png) · [可缩放 SVG](images/main-flow.svg)

紫色箭头表示继续执行同一批请求，绿色箭头表示将更新后的消息发给模型。工具返回值沿 `search_web() / read_document() → run_tool() → tools() → agent_loop()` 逐层传回。

### 一次模型调用和一次 Agent 运行

一次模型调用产生一条回复。一次 Agent 运行可以包含多轮模型调用，Python 负责组织上下文、执行工具和判断何时停止。旅行助手的目标是规划杭州两日游。模型从消息中观察偏好和限制，提出读文件或搜索的请求。Python 执行行动，再把成功结果或错误作为反馈写入消息。

### 从启动到保存

1. 模块加载时确定 `ROOT`、定义函数和常量。直接运行脚本时，入口判断触发 [main()](../travel_assistant/main_zh.py#L231)。
2. `load_config()` 加载上一级目录的 .env，检查四项配置，缺失就尽早报错。创建 Tavily 客户端时尚未搜索。初始化 system、user 两条消息和共享计数器。
3. 闭包 `model` 提供 config，闭包 `tools` 提供 search_client 和 counts。传入的是函数对象。循环里的局部参数 `run_tool` 指向 tools，后者调用模块级同名函数。多次调用复用同一个计数器。
4. `Path` 拼接只构造路径，`mkdir(parents=True)` 才创建目录。按时间戳分开保存，方便对比和调试。
5. 正常返回后写 answer.md。进入 try 后，即使循环抛出异常，finally 仍尝试保存 messages.json，异常继续传播。配置加载失败发生在 try 之前，没有本次日志。

### 从工具声明到模型回复

我在源码里把工具说明和提示词分开理解。工具说明介绍通用能力，提示词规定这次任务如何使用这些能力。

| 内容 | 在请求里的位置 | 旅行助手中的例子 |
|---|---|---|
| `SYSTEM` | `messages[0]` 的 system 消息 | 先读再搜，把网页当作参考资料，区分事实和估算 |
| `TASK` | `messages[1]` 的 user 消息 | 读 A.md、B.md，规划杭州两日游并附来源 |
| [TOOLS](../travel_assistant/main_zh.py#L78) | 请求体的 `tools` 字段 | 声明两个函数的名称、用途和参数格式 |

**什么叫“已声明”？** 在 TOOLS 中描述函数，模型就能看到如何请求调用。Python 端还要在 `run_tool()` 中明确处理这个名字。只加一条工具说明，程序仍然无法执行新工具。

JSON 表示数据，JSON Schema 描述数据需要满足的条件。以读文件为例，`properties` 定义字符串字段 name，`required` 要求提供它，`additionalProperties: false` 禁止多余字段。Python 用 `isinstance(args, dict)` 和 `set(args) == {"name"}` 检查结构。即使键集合正确，值也可能是数字或全空格，仍需由 `read_document()` 检查。

[call_model()](../travel_assistant/main_zh.py#L139) 负责把两边接起来。

1. **发送**。把模型名、完整消息列表和工具说明放进 payload。`tool_choice="auto"` 允许模型请求工具或直接回答，`stream=False` 让程序一次读取完整响应。`json.dumps(payload).encode("utf-8")` 将字典转为 JSON 文本，再转为请求体字节。
2. **接收**。`json.load(response)["choices"][0]` 读取第一个候选输出。先检查 `finish_reason` 是否是 `stop` 或 `tool_calls`，再返回其中的 `message`。循环接到的 `reply` 就是这条消息。
3. **决定下一步**。接口的结束原因描述本次生成如何结束。循环另外查看 `reply.get("tool_calls") or []`，决定执行工具还是返回答案。

#### 跟踪一次 A.md 请求

| 阶段 | 谁做了什么 |
|---|---|
| 定义任务 | Python 将 `SYSTEM` 放入 system 消息，将 `TASK` 放入 user 消息。文件名来自任务，正文来自工具。 |
| 发送请求 | `call_model` 将完整 messages、TOOLS 和模型选项编码为 JSON 请求。TOOLS 描述可选函数及参数，函数实现留在本地。 |
| 生成请求 | 模型在 assistant.tool_calls 中给出 id、函数名 read_document 和参数字符串 `{"name":"A.md"}`。 |
| 记录决策 | `agent_loop` 先追加整条 assistant 消息。即使有多个请求，也只追加一条 assistant 消息。 |
| 执行 | `run_tool` 用 json.loads 解析参数，检查函数名、字典和键集合。`function["name"]` 是工具名，`args["name"]` 是文件名。 |
| 写回 | 工具返回字典，run_tool 用 json.dumps 转成字符串。循环逐条追加 tool 消息，用 tool_call_id 对应请求 id。 |
| 使用反馈 | 下一轮 model(messages) 才把新增信息发给模型。只写入文件或局部变量，模型无法据此调整行动。 |

### 跟踪一次搜索，理解参数和返回值

本地第二轮的第一条搜索词是“浙江省博物馆 官网 开放时间 预约”。模型提供了查询文本，程序还要提供能够访问 Tavily 的客户端。

<a id="search-client"></a>

#### 疑问一：为什么这里写 search_client，定义时却写 client？

```python
# main() 创建实例，定义闭包
search_client = TavilyClient(api_key=config["TAVILY_API_KEY"])

def tools(call):
    return run_tool(call, search_client, counts)

# 模块级 run_tool() 的搜索分支
result = search_web(search_client, args["query"])

# search_web() 的函数签名
def search_web(client, query):
    ...
```

上面是不同作用域的源码摘录。读到调用处，先看当前函数里有哪些变量，再按位置对照被调用函数的形参。

| [run_tool()](../travel_assistant/main_zh.py#L173) 传出的实参 | [search_web()](../travel_assistant/main_zh.py#L54) 接收的形参 | 值从哪里来 |
|---|---|---|
| `search_client` | `client` | main 创建的 TavilyClient 实例，由 tools 闭包传入 |
| `args["query"]` | `query` | 模型生成的参数字符串，经 `json.loads()` 解析后取出 |

**位置传参看顺序。** `search_client` 和 `client` 是不同作用域里的名字，引用同一个对象。改用关键字写成 `search_web(client=search_client, query=args["query"])` 也成立。等号左边对应函数定义，右边在调用者的作用域中求值。

模型只需要给出 query。客户端和计数器由 Python 保管，所以模型看到的工具参数比本地函数的参数少。实例化客户端时还没有搜索，执行 `client.search(...)` 才会发出请求。

<a id="return-path"></a>

#### 疑问二：run_tool() 的 return 为什么会回到 agent_loop()？

**每个 return 都把值交给直接调用它的位置。** 关键在于同名的 `run_tool` 在两个作用域里指向不同函数。

```python
# main() 中传入的第三个实参是 tools 函数对象
answer = agent_loop(messages, model, tools)

# agent_loop(messages, model, run_tool, max_calls=6) 内部
result = run_tool(call)  # 这里实际调用 tools(call)
```

在 [main() 的闭包](../travel_assistant/main_zh.py#L246) 中，`return run_tool(call, search_client, counts)` 可以拆成两行来读。

```python
def tools(call):
    text = run_tool(call, search_client, counts)  # 调用模块级函数
    return text                                  # 交回 agent_loop()
```

| 返回顺序 | 返回给谁 | 接到的值 |
|---|---|---|
| ① `search_web()` | 模块级 `run_tool()` | 字典，包含 ok、query 和 results |
| ② 模块级 `run_tool()` | `tools()` | `json.dumps(result, ensure_ascii=False)` 生成的字符串 |
| ③ `tools()` | [agent_loop()](../travel_assistant/main_zh.py#L207) | 原样传回的字符串，赋给循环里的 result |

两个函数都用了变量名 `result`。在模块级 `run_tool()` 里它指向字典，在循环里它指向字符串。随后循环把字符串放进 tool 消息的 `content`，用 `tool_call_id` 对应请求的 `id`。

**如果漏写闭包里的 return 会怎样？** 假设请求合法、额度充足、搜索成功，单独写 `run_tool(call, search_client, counts)` 仍会发起搜索并更新计数。闭包执行到末尾隐式返回 `None`，循环得到的 result 和写入的 content 都是 `None`，保存到 JSON 时显示为 `null`。下一轮输入里没有搜索正文。

### 两处 append 与本地三轮记录

| 在哪里 | 加入什么 | 如果删掉这一处 |
|---|---|---|
| 外层 `messages.append(reply)` | 整条 assistant 回复，含本批请求 | reply 仍在，工具仍可执行，但历史里的工具结果找不到原请求 |
| 内层 `messages.append({...})` | 每个请求对应一条 tool 消息 | result 先指向 A 的结果，再指向 B 的结果。历史只留下请求，缺少两个结果 |

两种情况下，请求与结果都无法完整配对。**写入、发送、保存**发生在三个位置。append 更新本地列表，下一轮 model(messages) 才发送新增内容，finally 把已有记录写入磁盘。

| 本地轮次 | 发给模型的消息数 | 模型回复 | 本轮结束消息数 |
|---|---:|---|---:|
| 1 | 2 | 请求读取两份文档 | 5 |
| 2 | 5 | 请求四次搜索 | 10 |
| 3 | 10 | 返回行程 | 11 |

我用这个等式核对消息数。2 条初始消息 + 3 条 assistant + 6 条 tool = 11 条。main 与 agent_loop 共享列表，append 原地修改，所以第二轮模型调用失败时，main 仍可保存前 5 条消息。

相互独立的请求可以一次提出。这里 Python 逐个执行，同一批关键词在执行前已经确定。若先查展馆的位置，再查询最近展馆的开放时间，就需要分轮。教程把搜索拆为两批，因此多一次让模型根据反馈调整查询的机会。

### 工具边界与异常

- `read_document` 拒绝空白文件名、绝对路径、带盘符路径和解析后超出 documents 的路径。确认是文件后按 UTF-8 读取。代码没有限定 .md 后缀。
- `search_web` 检查去除首尾空白后的长度为 1–200，实际传入原 query。`include_answer=False` 让模型自己综合资料。每次最多取 3 条，保留标题、URL 和每条摘要前 1500 个字符。搜索成功不保证有结果或来源可靠。
- `NoRedirect` 禁止模型请求自动重定向，避免把密钥转发到其他地址。模型接口的 HTTP 或连接错误会中断运行。
- 参数、文件或搜索错误通常变成带有 ok=false 的工具反馈。循环是否继续取决于后续回复和剩余额度。

### 正常结束与任务完成

`reply.get("tool_calls") or []` 将缺失、None 和空列表统一处理。get 的默认值只在键缺失时生效。没有请求就返回 `reply.get("content") or ""`，因此可能创建空的 answer.md。

| 预算 | 当前实现 |
|---|---|
| 6 次模型调用 | 最后一轮可以直接返回。若仍请求工具且额度足够，执行、写回后抛出 RuntimeError，模型看不到这批结果。 |
| 8 次工具处理 | 解析参数前计数，非法请求也占额度。第 9 次在 try 之前抛出 RuntimeError。 |
| 4 次搜索尝试 | 搜索前计数。总工具额度允许时，第 5 次搜索请求得到错误反馈，不再访问搜索服务。 |

我的改进方案是在预算内最后一轮禁用工具，让模型依据已有资料作答，资料不足时说明缺项。这样不增加调用次数，但可能影响回答质量。还应分别检查两份文件是否读取成功、是否有成功搜索、答案去掉空白后是否有内容。次数本身无法证明成功，答案质量还需单独评估。

#### 用今天的三轮练习检查停止条件

设 `max_calls=3`，第一轮读两份文件，第二轮搜索两次，所有工具成功执行。第三轮开始前已有 8 条消息。

| 第三轮行为 | 最终消息数 | 假设写盘成功，本次目录留下的文件 |
|---|---:|---|
| 直接回答 | 8 + 1 = 9 | answer.md 和 messages.json |
| 再搜索一次 | 8 + 1 + 1 = 10 | 仅 messages.json，最后一条是 tool |

循环末尾的 `raise` 与外层 `for` 对齐，只有循环耗尽才走到这里。若缩进到外层循环里面，第一批工具执行完就会抛出异常。异常会经过 finally 再向外传播。同样，try 中执行 return 时也会先运行 finally，再把值交给调用者。

---

## 学习任务概览

### 1. 概念起步：正文 1.1–1.2

先读 [教程第一章](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/docs/zh/part01/chapter01.md) 的 1.1–1.2，再尝试用自己的话回答：

1. 一次 LLM 调用与一次 Agent 运行有什么区别？
2. 模型提出工具请求后，真正读取文件或搜索网页的是谁？
3. 工具结果已写入日志但未加入下一轮 `messages`，模型能否使用它？为什么？
4. 在旅行助手中，目标、观察、行动和反馈各对应什么？

验收：能用 `main_zh.py` 中的具体函数或消息字段举例，而不只复述概念。

### 2. 原始运行与输出

本次[基线实验](../experiments/01-baseline/README.md)已跑通。先读 [answer.md](../experiments/01-baseline/answer.md)，再读 [messages.json](../experiments/01-baseline/messages.json)。如需重新运行，在 `chapter01` 下执行 `uv run --locked python -X utf8 travel_assistant/main_zh.py`。这会调用模型和 Tavily，可能消耗额度。

命令拆解：`uv run --locked` 选择本章锁定环境；`python -X utf8` 使用 UTF-8 模式；末尾路径启动旅行助手。

### 3. 源码阅读顺序

以下行号对应 [中文注释版](../travel_assistant/main_zh.py)。可对照[教程原版](https://github.com/datawhalechina/how-agentic/blob/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter01/travel_assistant/main.py)阅读。

1. `documents/A.md`、`B.md` 与 `TASK`、`SYSTEM`（116–128 行）：任务目标与输入边界。
2. `main()`（231 起）：配置、初始 `messages`、闭包、输出目录。
3. `agent_loop()`（207 起）：模型调用、追加回复、分发工具、追加结果、终止。
4. `TOOLS`（78 起）与 `call_model()`（139 起）：JSON Schema 如何随请求发给模型；响应结构如何读出。
5. `run_tool()`（173 起）：解析工具名和 JSON 参数、计数、错误反馈。
6. `read_document()`（35 起）和 `search_web()`（54 起）：实际 I/O、路径边界和搜索结果裁剪。
7. `load_config()`（24 起）及 `NoRedirect`（132 起）：配置与网络安全边界。

画出这条链：`main → agent_loop → call_model → tool_calls → run_tool → read_document/search_web → tool message → call_model`。标注每一步由模型还是 Python 程序执行。

### 4. 轨迹分析

按 `messages.json` 的顺序记录每轮：模型收到的新增信息、提出的工具请求、工具结果的 `ok` 状态、下轮输入增量、继续或结束的原因。已有记录为 3 条 assistant 回复、6 次工具请求。注意 `tool_call_id` 要与请求 `id` 对上；轨迹只能证明可见行为，不能证明模型内部推理。

检查最终回答是否覆盖预算、步行上限、17:00 前取行李、日期未定、来源链接；把“有搜索证据”“估算”“尚未验证”分开。尤其核查官方来源不足、良渚往返时间和步行量。
