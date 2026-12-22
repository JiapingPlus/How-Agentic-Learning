# 第三章 · 理解上下文

[实验笔记](notes/experiment_notes.md) · [打印版 PDF](notes/experiment_notes.pdf) · [总览图](notes/images/01-map.svg) · [三道综合题与完整流程图](exercises/README.md) · [章节学习笔记](../notes/study_notes.md) · [源码阅读清单](../notes/source_reading_checklist.md)

| 实验 | 实验数据 | 导图 | 终端记录 | 原始目录名 |
| --- | --- | --- | --- | --- |
| 热身 状态更新 | [历史](warmup/history.json) · [请求](warmup/request.json) | [流程](notes/images/02-map.svg) | [截图](warmup/screenshots/terminal.png) | practice-20261222-163018-3ec16c |
| 3-1 分词与模板 | [结果页](3-1/experience.html) · [汇总](3-1/summary.csv) | [流程](notes/images/03-map.svg) | [截图](3-1/screenshots/terminal.png) | 20261222T154146_4e02f45e |
| 3-2 压缩与恢复 | [结果页](3-2/experience.html) · [宽组](3-2/28000/itinerary.md) · [紧组](3-2/12000/itinerary.md) | [流程](notes/images/04-map.svg) | [实际请求](3-2/12000/requests.jsonl) | 20261222-170235-8e230d |
| 3-3 KV 复用 | [结果页](3-3/experience.html) · [核验](3-3/verification.json) | [流程](notes/images/05-map.svg) | [运行](3-3/screenshots/terminal.png) · [检查](3-3/screenshots/check.png) | 20261222T161504_53576556 |
| 3-4 前缀复用 | [本地程序](3-4/prefix_demo.py) · [教材记录](3-4/textbook-measurements.json) | [流程](notes/images/06-map.svg) | [截图](3-4/screenshots/terminal.png) | 3-4_prefix_cache |

[综合题一 · 预算](notes/images/07-map.svg) · [综合题二 · 企业知识库](notes/images/08-map.svg) · [综合题三 · 评估](notes/images/09-map.svg) · [企业示例源码](exercises/enterprise_agent.py) · [测试](exercises/test_enterprise_agent.py)

3-1 至 3-3 可将结果页下载到本地打开。3-2 紧预算组已写入并回读，最终答复因超限停止。[离线复算](3-2/check_budget.py)只处理日志副本。3-4 本机组装 16 条请求，未调用 DeepSeek。8 条真实测量来自教材，单独保存。

实验记录摘自 [How-Agentic 第三章](https://github.com/datawhalechina/how-agentic/tree/6758e42c9626fab922af1c80dcf7efc1f2004adf/code/chapter03)。保留测量、行程、归档及验证记录，省略模型权重和依赖源码快照。独立复核 3-1、3-3 请在教程原始运行目录执行。3-2、3-4 两个跟练脚本默认同级有 how-agentic 教程仓库。笔记与示例沿用[仓库许可](../../LICENSE)。
