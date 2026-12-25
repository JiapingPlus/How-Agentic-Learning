# How-Agentic Learning

个人学习仓库，跟随 Datawhale 的 [How-Agentic](https://github.com/datawhalechina/how-agentic) 阅读、调试和实现智能体。

## 学习导航

| 章节 | 笔记 | 实验 |
| --- | --- | --- |
| [01 · 认识智能体](chapter01/README.md) | [学习笔记](chapter01/notes/study_notes.md) · [PDF](chapter01/notes/study_notes.pdf) · [源码复习](chapter01/notes/review_notes.md) | [旅行助手基线](chapter01/experiments/01-baseline/README.md) |
| [02 · 工具与执行](chapter02/notes/) | [学习笔记](chapter02/notes/study_notes.md) · [PDF](chapter02/notes/study_notes.pdf) · [源码阅读清单](chapter02/notes/source_reading_checklist.md) · [PDF](chapter02/notes/source_reading_checklist.pdf) | [实验 2-1 至 2-5](chapter02/experiments/README.md) · [实验笔记](chapter02/experiments/notes/experiment_notes.md) · [PDF](chapter02/experiments/notes/experiment_notes.pdf) |
| [03 · 理解上下文](chapter03/notes/) | [学习笔记](chapter03/notes/study_notes.md) · [PDF](chapter03/notes/study_notes.pdf) · [源码阅读清单](chapter03/notes/source_reading_checklist.md) · [PDF](chapter03/notes/source_reading_checklist.pdf) | [实验 3-1 至 3-4](chapter03/experiments/README.md) · [实验笔记](chapter03/experiments/notes/experiment_notes.md) · [PDF](chapter03/experiments/notes/experiment_notes.pdf) · [综合思考题](chapter03/experiments/exercises/README.md) |
| [04 · 知识与记忆](chapter04/notes/) | [学习笔记](chapter04/notes/study_notes.md) · [PDF](chapter04/notes/study_notes.pdf) · [源码阅读清单](chapter04/notes/source_reading_checklist.md) · [PDF](chapter04/notes/source_reading_checklist.pdf) | [实验 4-1 至 4-3](chapter04/experiments/README.md) · [实验笔记](chapter04/experiments/notes/experiment_notes.md) · [PDF](chapter04/experiments/notes/experiment_notes.pdf) · [思考题与离线核验](chapter04/experiments/exercises/README.md) |

第一章用杭州两日游任务跟踪一次完整的 Agent 运行。可以直接阅读[消息轨迹](chapter01/experiments/01-baseline/messages.json)，也可以按[环境配置](chapter01/README.md#setup)在本地运行。

第二章在第一章旅行助手的基础上，学习工具登记、参数校验、执行反馈与异常恢复，以及 MCP、Agent Skills 和工具按需加载。可以先查看[源码流程图](chapter02/notes/images/00-travel_assistant.svg)，再结合源码阅读清单学习。

第三章从旅行助手连续修改行程的过程出发，观察模型每次调用能看到哪些信息。可以先看[章节思维导图](chapter03/notes/chapter03-mind-map.svg)，再跟着[源码流程图](chapter03/notes/images/00-travel_assistant.svg)学习输入预算、压缩与回读，最后通过实验比较 KV 缓存和前缀缓存的作用。[企业知识库示例](chapter03/experiments/exercises/enterprise_agent.py)将这些知识应用到制度检索和引用核对中。

第四章用旅行助手学习知识检索与跨会话记忆。先看[章节思维导图](chapter04/notes/chapter04-mind-map.svg)和[源码流程图](chapter04/notes/images/00-travel_assistant.svg)，再对照[龙井村的检索排名](chapter04/experiments/4-1/summary.csv)，核查[杭州东站回答](chapter04/experiments/4-2/east_station/answer.md)中的站名。最后比较[第 2 轮](chapter04/experiments/4-3/turn-02/answer.md)和[第 4 轮](chapter04/experiments/4-3/turn-04/answer.md)，观察兴趣改变后，同一个问题如何得到不同推荐。

## 来源与许可

学习材料与示例代码来自 Datawhale [How-Agentic](https://github.com/datawhalechina/how-agentic)。

- [第一章 · 认识智能体](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter01)：将原脚本分为两份，重写中英文学习注释，保留原始执行逻辑、示例资料与环境文件。
- [第二章 · 工具与执行](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter02)：整理章节学习笔记、源码阅读清单及个人理解。
- [第三章 · 理解上下文](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03) 的笔记与实验记录涵盖分词、上下文恢复和计算复用。实验 3-4 区分本机前缀比较与教材提供的服务端测量。
- [第四章 · 知识与记忆](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04) 收录本地检索、基于指南的问答和九轮记忆回放。杭州、苏州指南来自维基导游贡献者，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans) 提供，版本和贡献历史见[来源清单](chapter04/experiments/4-1/sources.json)。

改编内容沿用 [CC BY-NC-SA 4.0](LICENSE)。第三方依赖各自遵循其原许可。
