# 第二章 · 工具与执行

[实验笔记](notes/experiment_notes.md) · [打印版 PDF](notes/experiment_notes.pdf) · [总览图](notes/images/01-map.svg) · [章节学习笔记](../notes/study_notes.md)

| 实验 | 实验数据 | 导图 | 终端记录 | 原始目录名 |
| --- | --- | --- | --- | --- |
| 2-1 参数与版本 | [结果](2-1/result.json) | [流程](notes/images/02-map.svg) | [截图](2-1/screenshots/terminal.png) | 2-1_validation_update |
| 2-2 未知结果 | [结果](2-2/result.json) | [流程](notes/images/03-map.svg) | [截图](2-2/screenshots/terminal.png) | 2-2_result_recovery |
| 2-3 地图 MCP | [行程](2-3/1/itinerary.md) | [流程](notes/images/04-map.svg) | [截图](2-3/screenshots/terminal.png) | 20261219-231559-22a266 |
| 2-4 Skill 采用 | [无指南](2-4/1/itinerary.md) · [提供指南](2-4/2/itinerary.md) | [流程](notes/images/05-map.svg) | [截图](2-4/screenshots/terminal.png) | 20261219-232517-b21261 |
| 2-5 工具发现 | [全量](2-5/1/itinerary.md) · [按需](2-5/2/itinerary.md) | [流程](notes/images/06-map.svg) | [截图](2-5/screenshots/terminal.png) | 20261219-233433-a6f47a |

每个实验目录的 `experience.html` 可下载后用浏览器打开。2-1 和 2-2 取自教程的独立实验目录。2-3 至 2-5 取自 `code/chapter02/travel_assistant/runs/`，保留数字子目录与原始文件。2-4、2-5 均使用默认 3 公里上限。

高德接入记录按排查阶段保存，包含[首次失败](2-3/screenshots/error-a.png)、[再次失败](2-3/screenshots/error-b.png)、[控制台表头](2-3/screenshots/console.png)和[成功自检](2-3/screenshots/check.png)。

## 如何核对记录

- `requests.jsonl` 每行是一轮模型输入，可检查工具定义和历史消息。
- `messages.json` 记录调用参数与反馈，可核对错误和重试。
- `usage.jsonl` 逐轮统计输入、输出与总 Token。总量是各行 total_tokens 之和。
- `answer.md` 是模型答复，`itinerary.md` 是实际保存的行程。
