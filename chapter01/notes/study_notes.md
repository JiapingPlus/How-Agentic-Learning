# 认识智能体

## 一、智能体的定义与特征

**智能体（Agent）**：

- 能够感知**环境**、依据目标自主**选择**并执行**行动**，并利用环境反馈持续**决策**的系统。
- 依据目标和已有信息选择行动，并利用执行反馈持续调整判断。

**环境**：智能体与之交互的外部对象及其变化过程

智能体通过与环境的持续交互逐步接近目标：先获取**信息**，再据此**选择**并执行**操作**，随后根据**结果**决定下一步 → **智能体循环**（Agent Loop）

**目标**明确了希望达成的结果，为后续行动提供方向。

**感知**是接收和整理环境信息的过程，由此获得的信息称为**观察**。

**思考**是结合目标、当前观察以及已有信息作出判断的过程。

**行动**是将判断落实为具体操作的过程。

当行动产生的新信息返回决策过程，就形成了**反馈**。

**大模型**：解析任务、整理材料，提出下一步操作。程序将任务要求和相关信息发送给大模型，再接收模型输出（一次模型调用）。**运行程序**调用对应的**工具（Tool）**来完成操作。

**工具：**程序提供的**可调用能力**，例如列出文件、创建文件夹或移动文件的函数。

模型负责提出下一步，运行程序负责协调调用与反馈，工具则负责执行具体操作。

**软件智能体**：组织上下文、调用模型、执行工具、写回结果来推进任务。

![智能体循环](images/01-智能体循环.svg)

## 二、上下文与决策

**上下文（Context）**是一次模型调用中，模型能够利用的全部输入信息。

文件列表进入上下文的过程：

![文件列表进入上下文](images/02-文件列表进入上下文.svg)

绿色：本次查看操作取得并加入输入的信息（比如文件名称、类型）

**上下文工程（Context Engineering）**：围绕任务需要去设计模型输入的选择、排列与更新方式

总之：明确模型需要哪些输入→ 连接模型调用、工具执行、结果回传

## 三、旅行助手

如何连接模型与工具，实现循环：

模型：读取本地文件中的个人偏好、行程约束 → 搜索相关资料 → 生成旅游建议

程序提供两个工具：文件读取、网页搜索（使用了Tavily）

## 四、旅行助手运行轨迹分析

> **问**　为什么每次模型调用的分工不同？比如第一次就是读取偏好与约束、第二次就是查询候选地点。这是怎么做到的呢？

**答**

1）第一次调用中，模型提出两条读取请求（`A.md`和`B.md`），程序分别执行并将两份文件的正文写入消息列表。因此，第二次调用能同时参考旅行偏好与行程约束：历史文化和自然风景决定了候选地点，公共交通与步行上限则影响路线安排。

通过读取文件，原本存放在外部的信息真正成为了后续判断的依据。

2）获得第一批搜索结果后，模型继续查询龙翔桥交通与中国茶叶博物馆的参观资料。每次搜索返回的标题、链接和摘要都会随消息列表进入下一次调用，模型据此判断是继续补充资料，还是直接组织回答。

程序只规定了可用工具和调用上限，具体的查询内容与先后顺序均由模型生成。所以这四次调用只是一条可能的执行路径，重复运行时未必会呈现完全相同的顺序。

3）第四次调用返回了行程建议，消息中不再包含工具请求，循环随之结束。

> 总结：前一步获得的结果，成为了后一步决策的输入。

![旅行助手执行轨迹](images/03-旅行助手执行轨迹.svg)

> **问**　为什么Agent需要loop呢？

开发者往往无法提前确定一个任务究竟需要多少轮模型调用，因此引入Loop。

![模型与工具循环](images/04-模型与工具循环.png)

> Loop使系统能够反复完成：决策→行动→观察→更新上下文→再次决策

## 五、工作流与智能体

**工作流（Workflow）**：沿预设路径推进的系统；按照预先设定的步骤及流转规则组织任务的方式。可以包含条件分支、循环和异常处理。

**智能体**：由模型动态组织的系统。让模型根据目标与执行反馈，持续决定下一步行动。

- 程序依然规定了可用工具和操作范围，但不必预先写明每一次工具调用的先后顺序。
- 可以依据当前材料，自行决定先读哪份、是否继续查找相关段落，以及何时生成回答。

二者的差别在于推进路径由谁决定。

![工作流与模型决策](images/05-工作流与模型决策.png)

**Agentic**：围绕目标选择行动、并利用反馈持续调整的特征

- 旅行助手：代码提供了读取和搜索工具，模型在读取偏好后自行拟定查询内容，再根据搜索结果决定继续补充查询还是给出建议。

**自主性**：系统在给定目标和约束下，自行作出并执行决定的范围与程度

旅行助手可以自主生成搜索关键词，但只能使用程序提供的读取和搜索工具。

> → 设计系统时，可以将决策范围与执行权限分开考量

**组合使用工作流与智能体**

- 固定流程中的某个环节可以允许模型连续调用工具进行探索
- 模型主导的循环可以调用固定程序完成精确计算
- 任务步骤清晰明确时：优选预设流程，更便于核查和复现
- 后续步骤难以提前穷举时：由模型依据执行反馈动态选择（承担额外调用、判断失误的代价）

## 六、从运行循环到智能体系统

关于`main.py`：

- 模型调用函数负责准备并发送请求
- 工具函数负责读取文件或搜索网页
- 执行程序负责核验参数并返回结果
- 循环将这些环节串联起来，使任务得以连续推进

同一个模型每次会产生不同的行为，因为每次传入的message都发生了变化。

**智能体运行系统（Agent Harness）：**由模型组织输入、执行操作并控制运行的程序与支撑组件

**Agent Loop：**其中反复推进任务的核心过程

**在现有Agent Loop基础上扩展能力→最直接的方式：增加工具**

- 新增一个保存行程的函数→Agent可将方案写入本地文件
- 工具由其他程序/外部服务提供→ 通过模型上下文协议(MCP, Model Context Protocol)进行连接
    - MCP：为不同程序之间交换工具信息、发送请求和返回结果提供了统一规范

**其他方式：Agent Skill**

- 通过Agent Skill来组织可复用的任务指导及相关资源。

智能体组件的配合关系：

![智能体组件协作](images/06-智能体组件协作.svg)

> 运行系统统筹模型调用与工具执行，相关资料与任务指导按需进入上下文，执行结果再返回循环，成为后续判断的依据。

## 七、总结

运行循环：

- 程序向模型发送信息
- 执行模型提出的工具请求
- 将结果交回模型

**运行系统（Harness）**：负责组织输入、连接工具、控制执行

## 八、思考题

### 1. 感知、决策与行动

> 在整理下载文件夹的例子中，查看文件列表、判断文件类别和移动文件分别起什么作用？移动结果为什么还需要返回给助手？

查看文件列表：感知（Perception），让助手获取当前文件夹中的信息。

判断文件类别：决策（Decision-making），助手根据已有信息和任务目标，判断文件如何分类。

移动文件：行动（Action），将之前的判断落实为实际操作。

移动结果需要作为反馈（Feedback）返回给助手，让助手知道之前的操作是否成功，以及当前环境发生了什么变化，从而决定下一步该做什么。

### 2. 模型与程序

> 在第 1.3 节的代码中，模型提出读取文件的请求后，哪个函数负责执行？为什么仅向模型提供工具说明还无法读取文件？

**我的初答**

`read_document()`负责执行。

因为工具说明只是介绍通用能力，向模型说明函数的用途与参数格式。它无法像`call_model()`一样把消息与工具说明一并发送给模型。

**订正**

把**发送模型请求**和**实际执行工具**混淆了。即使`call_model()`成功将工具说明发给模型，文件也不会因此被读取。

![工具声明与执行职责](images/07-工具声明与执行职责.png)

> **模型负责提出操作请求，程序负责组织执行，工具负责完成具体操作。**

**整理后的回答**

模型提出读取文件的请求后，Python 程序通过 `run_tool()` 解析工具名称和参数，完成必要的检查后，再调用 `read_document()` 实际读取文件。

工具说明只是向模型介绍工具的名称、用途以及参数格式，让模型知道可以使用哪些工具、应该如何提出请求。

模型本身无法直接访问本地文件系统，因此还需要 Python 程序执行对应的工具函数，才能真正获得文件内容。

### 3. 上下文与反馈

> 第一次调用后，两份文件的内容通过什么方式进入下一次模型输入？如果只返回“读取成功”，模型能否据此获知文件中的旅行偏好？

**我的初答**

两份文件被存储到results中，然后被`call_model()`更新message，最后通过message传入下一次模型输入中。
不可以。这样获取到的行动结果就不能让模型获知。

**订正**

- 代码使用的是 `result`，每次保存一个工具的执行结果。
- 两份文件的内容最终分别保存在两条 `tool` 消息中。
- 更新 `messages` 的函数是 `agent_loop()`，而 `call_model()` 负责发送更新后的消息。

**整理后的回答**

第一次模型调用后，模型提出读取 `A.md` 和 `B.md` 的请求。

Python 程序分别执行这两个工具请求，将读取到的文件正文作为工具执行结果返回。

随后，`agent_loop()` 将两个结果分别以 `role="tool"` 的形式追加到 `messages` 中，并通过 `tool_call_id` 与之前的工具请求进行匹配。

下一次调用模型时，`call_model()` 会将更新后的整个 `messages` 列表发送给模型，因此模型能够获得具体的旅行偏好和行程约束。

如果只返回“读取成功”，模型只能知道读取操作已经完成，无法知道文件中具体写了什么，也就无法根据这些信息进行后续判断。

### 4. 循环与结果

> `agent_loop` 在什么情况下返回回答？为什么即便生成了旅行建议，仍需检查建议是否满足任务要求？

**我的初答**

在Loop轮次exhaust之前返回回答。

因为LLM可能没有严格执行规定的操作。因为由模型动态规划运行轨迹、调用工具的先后，生成的建议不一定满足任务要求，可能出现偏差。

```python
for _ in range(max_calls):
    reply = model(messages)
    messages.append(reply)

    calls = reply.get("tool_calls") or []

    if not calls:
        return reply.get("content") or ""

    for call in calls:
        result = run_tool(call)
        messages.append({
            "role": "tool",
            "tool_call_id": call["id"],
            "content": result,
        })

raise RuntimeError("已达到模型调用上限")
```

![循环退出条件](images/08-循环退出条件.png)

![循环分支与返回](images/09-循环分支与返回.png)

**整理后的回答**

当模型返回的消息中不再包含工具请求时，`agent_loop()` 会返回模型生成的回答，结束循环。

如果已经达到最大模型调用次数，模型仍然在提出工具请求，程序就会抛出异常并停止运行。

即使模型已经生成了旅行建议，仍然需要检查它是否满足任务要求。

因为模型可能没有严格遵守用户的约束，也可能根据不完整或不准确的资料作出判断。

例如，模型虽然给出了旅行路线，但并没有实际计算每天的步行距离，因此无法保证每天的步行距离确实不超过 8 公里。

### 5. 工作流与 Agentic

> 如果程序预先规定“读取文件、搜索一次、生成方案”，即使每一步都使用了模型，它与本章的行动循环仍有哪些区别？在本章的循环中，哪些决定是由模型作出的？

**我的初答**

行动循环是由模型动态组织的。这种预先规定让任务推进的路径由程序预设，所以与行动循环不同。

调用关系：

![决策与执行分工](images/10-决策与执行分工.png)

![旅行助手调用关系](images/11-旅行助手调用关系.png)

**整理后的回答**

如果程序预先规定了读取文件、搜索一次和生成方案，那么整个任务的推进路径已经由开发者提前设定好了。

即使其中的每一步都使用了模型，模型也主要是在完成程序指定的子任务，这属于预设的工作流（Workflow）。

而在本章的 Agent Loop 中，程序提前规定了任务目标、可用工具和执行限制，模型可以根据当前上下文以及之前获得的反馈，动态决定下一步应该做什么。

例如，模型可以决定使用哪个工具、搜索哪些关键词、是否需要继续补充资料，以及什么时候生成最终回答。

因此，两者的主要区别在于任务推进路径由谁决定，以及模型拥有多大的自主决策空间。

### 6. 系统组成

> Agent Loop 与 Harness 是什么关系？结合已有代码，说明循环之外的模型调用函数和工具函数分别承担什么职责。

**我的初答**

Agent Loop是运行循环，而Harness是循环之外的运行系统，负责组织输入、连接工具、控制执行。

循环之外的模型调用函数承担模型的组织输入、让模型执行操作、控制模型运行。

工具函数承担增加外部的工具，或保存所有工具？

**订正**

混淆了工具定义、工具管理与工具执行。

![智能体运行系统架构](images/12-智能体运行系统架构.png)

![函数与运行职责](images/13-函数与运行职责.png)

![模型调用与工具分发](images/14-模型调用与工具分发.png)

![五个核心函数](images/15-五个核心函数.png)

**包装函数（Wrapper Functions）：提前绑定运行所需的配置和资源**

```python
def model(current_messages):
    return call_model(current_messages, config)

def tools(call):
    return run_tool(call, search_client, counts)
```

- `model()` 包装了模型调用函数。
- `tools()` 包装了工具分发函数。

这样 `agent_loop()` 就只需要关心传入消息和工具请求，无需关心 API 配置、搜索客户端和计数器等细节。

**整理后的回答**

在本章的代码中，**模型调用函数**`call_model()` 负责将消息列表和工具说明发送给模型服务，并接收和处理模型返回的结果。

**工具函数 `read_document()` 和 `search_web()`** 负责执行具体的外部操作，例如读取文件和搜索网页。

此外，`run_tool()` 负责检查模型提出的工具请求，并调用对应的工具函数。`agent_loop()` 则将模型调用、工具执行和结果反馈串联起来。

## 附录　旅行助手代码详解

### 总结

![旅行助手调用流程](images/16-旅行助手调用流程.png)

![组件与工程概念](images/17-组件与工程概念.png)

### Import Part · 模块导入

```python
# JSON:数据处理。API数据转换、保存运行轨迹。
import json
# os.getenv 读取当前进程的环境变量。
import os

# 用于日期与时间处理。用本地时间给每次运行创建独立目录。
from datetime import datetime
# 文件路径管理。读取文档、保存结果。
from pathlib import Path

# 处理HTTP错误、连接失败等问题。
from urllib.error import HTTPError, URLError
# HTTP请求。用于调用LLM API。
from urllib.request import HTTPRedirectHandler, Request, build_opener

# 第三方库，通过项目依赖安装
from dotenv import load_dotenv
# 客户端对象在 main 中创建，多次搜索用同一个对象。
from tavily import TavilyClient
```

### ROOT 与文件路径

```python
# __file__：表示当前的Python文件路径
# Path(__file__)：将路径字符串转换为Path对象，
#     以使用Path对象中提供的处理路径的各种方法。
# Path(__file__).resolve()：将路径解析为绝对路径，
#     同时处理路径中的..、符号链接等情况。
# Path(__file__).resolve().parent：获取当前文件所在的父目录
# -> 获取当前Python脚本所在目录的绝对路径
# 目的：让文件路径相对于当前脚本的位置确定，避免受到终端当前工作目录的影响。
ROOT = Path(__file__).resolve().parent
```

结构：

```text
D:/
└── AI_Engineer_Learning/
    └── How-Agentic-Learning/       ← ROOT.parent.parent
        └── chapter01/              ← ROOT.parent
            ├── .env.example
            └── travel_assistant/   ← ROOT
                ├── main_zh.py      ← __file__
                ├── main_en.py
                └── documents/
                    ├── A.md
                    └── B.md
```

`ROOT.parent` 是 chapter01，因为定义 `ROOT` 的时候，已经使用过一次 `.parent` 了。

```python
file_path = Path(__file__).resolve()
ROOT = file_path.parent
```

```python
file_path
# .../chapter01/travel_assistant/main_zh.py

ROOT
# .../chapter01/travel_assistant

ROOT.parent
# .../chapter01
```

每使用一次 `.parent`，就向上移动一级。

`ROOT / "documents" / "B.md"` ：`.parent` 用来向上获取父目录，而 `/` 用来拼接路径。

```python
ROOT
# .../travel_assistant

ROOT / "documents"
# .../travel_assistant/documents

ROOT / "documents" / "B.md"
# .../travel_assistant/documents/B.md
```

构造路径对象。最终指向的是B.md这个文件的完整路径。

（这也与Current working directory（cwd，当前工作目录）不同。）

移动项目后不需要修改ROOT。 `ROOT` 是根据当前 Python 脚本的实际位置动态计算出来的。只要项目内部的相对目录结构保持不变，移动整个项目后，程序仍然能够正确定位相关文件。 `ROOT` 运行时的实际值会根据项目移动的改变而改变。（Portability，可移植性）

### main() Part · 程序入口

```python
if __name__ == "__main__":
    main()
```

- 直接运行文件时，`__name__ == "__main__"`，因此执行 `main()`。
- 被另一个 Python 文件 import 时，`__name__ == "main_zh"`，因此 `if __name__ == "__main__":` 不成立，`main()` 不会自动执行。

- **Reusability（可复用性）**
- **Testability（可测试性）**

![程序启动入口](images/18-程序启动入口.png)

### main() · 运行流程

```python
def main():
    # (1) 进入load_config()函数
    config = load_config()

    # (2) 初始化搜索客户端Tavily Client
    # instantiation（实例化）：使用获取到的密钥创建一个TavilyClient实例
    # 只在main()中创建一次客户端
    # 就不用放在search_web()中，每次执行搜索都重新创建客户端
    search_client = TavilyClient(
        api_key=config["TAVILY_API_KEY"]
    )

    # (3) message，counts与State Management状态管理
    # 状态变量：message，list[dict]，用于保存消息历史、工具请求、工具结果
    # 帮助模型了解当前任务进展
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": TASK}
    ]

    # 状态变量：counts，用于保存工具调用和搜索次数
    # 帮助Python程序控制执行过程
    counts = {"tools": 0, "searches": 0}

    # (4) nested function，closure和dependency injection
    # 通过闭包将依赖提前绑定
    def model(current_messages): # current_messages: local
        # config: enclosing 被捕获的外层变量；来自外层main()
        return call_model(current_messages, config) # call_model: global

    def tools(call): # call:local
        # search_client: enclosing
        # counts: enclosing
        return run_tool(call, search_client, counts) # run_tool: global

    # (5) 输出形式。为每一次Agent运行创建独立的输出目录
    # datetime.now() 获取当前本地日期和时间，返回datetime对象
    # strftime(): 按照指定格式，将时间对象转换为字符串
    output = ROOT / "runs" / datetime.now().strftime(
        "%Y%m%d-%H%M%S-%f" # 年月日-时分秒-微秒
    )

    # 创建目录
    output.mkdir(parents=True)
    print("本次输出目录：", output)

    # (6) 函数作为参数
    try:
        answer = agent_loop(messages, model, tools)

        # 写入answer.md
        (output / "answer.md").write_text(
            answer, encoding="utf-8"
        )

        print(answer)

    finally:
        # 写入messages.json
        # json.dumps(): Python对象 -> JSON字符串
        (output / "messages.json").write_text(
            json.dumps(messages, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
```

### load_config()

```python
def load_config():
    # 加载环境变量(程序运行时能够访问的一组键值对。.env中保存了API KEY等配置）
    # 之后，这些配置就可以通过当前 Python 进程的环境变量访问。
    # ROOT.parent / ".env": .../chapter01/.env
    load_dotenv(ROOT.parent / ".env")

    # 获取程序所需要的配置
    # 四个字符串分别代表四个环境变量的名称
    names = (
        "BOOK_BASE_URL",
        "BOOK_API_KEY",
        "BOOK_MODEL",
        "TAVILY_API_KEY"
    )

    # 配置呈字典形式
    # {name:环境变量名称对应的值}
    # .strip()去除字符串首尾的空白字符
    config = {
        name: os.getenv(name, "").strip()
        for name in names
    }

    # 得到的config形式类似：
    # config = {
    # "BOOK_BASE_URL": "https://example.com/v1",
    # "BOOK_API_KEY": "example-key",
    # "BOOK_MODEL": "example-model",
    # "TAVILY_API_KEY": "example-search-key"
    # }

    # 检查配置是否完整
    missing = [
        name for name in names
        if not config[name]
    ]

    # 异常处理 Exception Handling
    if missing:
        raise ValueError(
            "请在 .env 中填写：" + ", ".join(missing)
        )

    # 得到的形式：
    # ValueError: 请在 .env 中填写：BOOK_MODEL, TAVILY_API_KEY

    # 返回配置字典，config = load_config()
    return config
```

### 配置加载流程

![配置加载流程](images/19-配置加载流程.png)

这样单独读取环境变量的好处：

![独立配置的设计原则](images/20-独立配置的设计原则.png)

### agent_loop()

```python
# 这个 run_tool 是局部参数
def agent_loop(messages, model, run_tool, max_calls=6):
    """
    每一轮循环：
    1) 将模型返回的消息追加到messages中
    2) 若消息包含工具请求，程序逐个执行，并以tool角色写入结果（"role":"tool"）
    3) 通过tool_call_id对应原请求的id
    4) 下一轮调用模型时，更新后的消息列表便包含了这些最新结果
    """

    # 外层循环
    # 循环对象：模型调用轮次（一次外层循环对应一次模型调用 LLM Call）
    for _ in range(max_calls):

        # 使用了main()中的闭包函数model()
        reply = model(messages)
        # 加入role=assistant，提出工具请求的消息
        messages.append(reply)
        calls = reply.get("tool_calls") or []

        if not calls:
            return reply.get("content") or ""

        # if not calls 否 -> 执行工具请求
        # 内层循环
        for call in calls:
            result = run_tool(call)

            # 工具结果通过调用 ID 对应到模型提出的请求
            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],
                "content": result,
            })
    raise RuntimeError("已达到模型调用上限")
```

![内外层循环对照](images/21-内外层循环对照.png)

> 外层循环负责持续决策，内层循环负责执行当前决策。

### read_document()

```python
def read_document(name):
    # isinstance(name, str): 检查变量是否为字符串
    # not name.strip(): 判断去除空白后是否为空
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name 必须是非空的相对文件路径")

    # relative -> A.md
    # base -> → .../travel_assistant/documents
    # path     → .../travel_assistant/documents/A.md
    # resolve(): 用于获得解析后的绝对路径，处理..、符号链接等路径成分
    relative = Path(name)
    base = (ROOT / "documents").resolve()
    path = (base / relative).resolve()

    # is_absolute(): 拒绝绝对路径
    # relative.drive：拒绝带盘符等驱动器信息的路径
    # is_relative_to(base): 判断解析后的路径是否位于资料目录内
    if (
        relative.is_absolute()
        or relative.drive
        or not path.is_relative_to(base)
    ):
        raise ValueError("只允许读取资料目录内的文件")

    # is_file(): 确认目标是实际文件
    if not path.is_file():
        raise ValueError("文件不存在")

    return {
        "ok": True,
        "name": name,
        "text": path.read_text(encoding="utf-8")
    }
```

### search_web()

```python
def search_web(client, query):
    if (
        not isinstance(query, str)
        or not 1 <= len(query.strip()) <= 200
    ):
        raise ValueError("query 必须为 1 到 200 个字符的查询文本")

    # client 指向 main() 中创建的客户端 search_client
    response = client.search(
        query=query,
        search_depth="basic",
        max_results=3,
        include_answer=False, # 不要求搜索服务生成综合回答
        include_raw_content=False, # 不要求返回完整网页正文
        timeout=30,
    )

    return {
        "ok": True,
        "query": query,
        "results": [
            {
                "title": item["title"],
                "url": item["url"],
                # 最多保留摘要的前 1500 个字符
                "content": item["content"][:1500]
            }
            for item in response["results"]
        ],
    }
```

### TOOLS、TASK 与 SYSTEM

**工具声明 (Declaration)**

声明工具就是向模型提供以下信息：

- 工具叫什么名字？
- 工具能够完成什么任务？
- 使用工具时需要提供什么参数？
- 参数需要满足什么条件？

TOOLS → 告知模型有哪些能力 → LLM → 返回工具名称和参数 → run_tool() → 校验并分发请求 → read_document() / search_web()

**TASK & SYSTEM：提示词设计**

![提示词与工具说明](images/22-提示词与工具说明.png)

- SYSTEM提供行为指导
- TASK提供最终目标
- TOOLS提供可选行动
- MESSAGE提供当前状态

    随着工具执行，模型可利用的信息持续发生变化，下一步的决策条件也随之变化。

发送位置：

```python
messages = [
    {"role": "system", "content": SYSTEM},
    {"role": "user", "content": TASK}
]
```

### call_model() · NoRedirect

```python
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

# - Inheritance（继承）：继承 HTTPRedirectHandler。
# - Method Overriding（方法重写）：重新定义父类的 redirect_request() 方法。
```

### call_model() · 请求与响应

```python
def call_model(messages, config):
    # 构造请求体payload
    payload = {
        "model": config["BOOK_MODEL"],
        "messages": messages,
        "tools": TOOLS, # 在这里提供工具说明
        "tool_choice": "auto",
        "stream": False, # 是否采用流式输出
    }

    # 构造HTTP请求
    request = Request(
        config["BOOK_BASE_URL"].rstrip("/") + "/chat/completions",

        # 请求的携带数据
        # Python dict -> JSON格式的str -> bytes -> HTTP请求体
        data=json.dumps(payload).encode("utf-8"),

        # 请求的附加信息
        headers={"Authorization": "Bearer " + config["BOOK_API_KEY"],
                 "Content-Type": "application/json"},
    )
    print("正在调用模型……")

    try:
        # build_opener(): 创建HTTP请求处理器
        # .open(): 实际发送请求
        with build_opener(NoRedirect).open(request, timeout=45) as response:

            # 解析响应中的JSON数据取出第一个候选输出
            choice = json.load(response)["choices"][0]

    # HTTP 层面发生错误，例如认证失败、额度限制等
    except HTTPError as exc:
        raise RuntimeError(
            f"模型接口返回 HTTP {exc.code}，请检查服务配置与额度。"
        ) from None

    # 连接失败等网络问题
    except URLError:
        raise RuntimeError("模型连接失败，请检查接口地址与网络。") from None

    # 被截断或被服务拒绝的输出不能当作正常完成。
    if choice.get("finish_reason") not in ("stop", "tool_calls"):
        raise RuntimeError("模型输出未正常结束，请检查服务返回。")

    # 这个就是agent_loop()中reply = model(messages)所得到的reply
    return choice["message"]
```

### run_tool()

```python
def run_tool(call, search_client, counts):

    # 先判断是否达到上限，再增加计数
    if counts["tools"] >= 8:
        raise RuntimeError("已达到工具调用上限")

    counts["tools"] += 1

    try:
        function = call["function"]
        name = function["name"] # 工具名称
        args = json.loads(function["arguments"])
        print("执行工具：", name)

        if (
            name == "read_document"
            and isinstance(args, dict)
            and set(args) == {"name"}
        ):
            result = read_document(args["name"]) # 工具参数中的文件名

        elif (
            name == "search_web"
            and isinstance(args, dict)
            and set(args) == {"query"}
        ):
            if counts["searches"] >= 4:
                result = {
                    "ok": False,
                    "error": "搜索次数已用尽，请根据已有资料回答并说明缺项。"
                }
            else:
                counts["searches"] += 1
                result = search_web(search_client, args["query"])
        else:
            raise ValueError("工具名称或参数字段无效")

    except (ValueError, KeyError, TypeError, OSError):
        result = {
            "ok": False,
            "error": "工具参数无效或文件无法读取，请检查工具说明与文件路径。"
        }

    except Exception:
        # 不将可能含请求信息的服务异常原文传给模型。
        result = {
            "ok": False,
            "error": "搜索服务请求失败，请检查配置、网络或额度。"
        }

    return json.dumps(result, ensure_ascii=False)
```

### 调用栈

```python
# main()中
def tools(call):
    return run_tool(call, search_client, counts)

answer = agent_loop(messages, model, tools)

# agent_loop()中
def agent_loop(messages, model, run_tool, max_calls=6):

    # run_tool指向main()定义的tools闭包
    result = run_tool(call)
    # 相当于调用
    # result = tools(call)
    # tools()内部调用了run_tool()
```

![搜索工具调用栈](images/23-搜索工具调用栈.png)

> 模块级 `run_tool()` 的返回值首先交给 `tools()`，再由 `tools()` 返回给 `agent_loop()`。
