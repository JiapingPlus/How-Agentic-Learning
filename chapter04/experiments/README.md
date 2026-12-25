# 第四章 · 知识与记忆

[实验笔记](notes/experiment_notes.md) · [打印版 PDF](notes/experiment_notes.pdf) · [总览图](notes/images/01-map.svg) · [思考题与离线核验](exercises/README.md) · [章节学习笔记](../notes/study_notes.md) · [源码阅读清单](../notes/source_reading_checklist.md)

| 实验 | 实验数据 | 导图 | 运行记录 |
| --- | --- | --- | --- |
| 4-1 不同说法能否找到同一份资料 | [结果页](4-1/experience.html) · [排名汇总](4-1/summary.csv) | [流程](notes/images/02-map.svg) | [命中片段](4-1/result.json) |
| 4-2 让回答有据可查 | [三题结果页](4-2/experience.html) · [检查要点](4-2/questions.json) | [流程](notes/images/03-map.svg) | [完整证据](4-2/transcript.json) · [东站请求](4-2/east_station/requests.jsonl) |
| 4-3 记忆怎样影响下一次建议 | [对照页](4-3/experience.html) · [九轮记录](4-3/transcript.json) | [流程](notes/images/04-map.svg) | [回放脚本数据](4-3/dialogue.json) · [数据库](4-3/preferences.sqlite) |

将 HTML 下载到本地打开。先对照两个问法的前三条正文，再核查东站回答中的站名，最后比较第 2、4 轮的推荐理由。运行 [check_results.py](exercises/check_results.py) 可离线复核。

## 运行条件与原始目录

4-1 在本地 CPU 运行 BM25、BGE 和 RRF，未启用重排。4-2 和 4-3 使用 Anthropic 与 BM25。4-3 采用教材对话和预设确认意图，模型实时提取候选并作答。原始回答中的错误保留，订正见笔记。

| 内容 | 原始目录名 | 原始回答 |
| --- | --- | --- |
| 茶文化检索 | 20261225-164100-847a2d | [18 条排名](4-1/summary.csv) |
| 东站接人 | rag-20261225-171808-2bc84a | [回答](4-2/east_station/answer.md) |
| 安检口与排队 | rag-20261225-171829-64d73d | [回答](4-2/missing_live_status/answer.md) |
| 大运河 | rag-20261225-171844-8ec251 | [回答](4-2/canal_history/answer.md) |
| 偏好修订与撤回 | memory-20261225-171825-37d323 | [第 2 轮](4-3/turn-02/answer.md) · [第 4 轮](4-3/turn-04/answer.md) |

4-2 使用教材的页面生成函数合并三次独立运行，题目分别保留请求、用量、消息与回答。没有采集终端截图，保留原始日志供复核。归档未包含密钥、依赖或模型权重。

实验基于 [How-Agentic 第四章](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter04)。指南来自维基导游杭州、苏州条目贡献者，按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hans) 提供，版本和贡献历史见[来源清单](4-1/sources.json)。快照无法代表实时运营情况。
