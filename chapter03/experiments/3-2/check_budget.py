"""对 3-2 实测日志做本地对照，不发请求，不执行工具，不改原日志。"""
import copy
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

CHAPTER = Path(__file__).resolve().parents[4] / "how-agentic/code/chapter03"
sys.path.insert(0, str(CHAPTER / "travel_assistant"))
from context import Archive, ContextBuilder, ContextBudgetExceeded, TaskState, split_turns

RUN = Path(__file__).parent / "12000"


def main():
    history = json.loads((RUN / "messages.json").read_text("utf8"))
    request = json.loads((RUN / "requests.jsonl").read_text("utf8").splitlines()[-1])
    tools = request["tools"]
    state = TaskState()
    state.values = next(json.loads(m["content"].split("\n", 1)[1])
                        for m in request["messages"] if m["role"] == "user"
                        and "walk_km_per_day" in m["content"])
    system, turns = split_turns(history)
    current = turns[-1]
    with TemporaryDirectory() as tmp:
        builder = ContextBuilder(state, Archive(tmp), 16000, 4000)
        for i in range(len(current) - 3, len(current) + 1):
            print("当前轮消息数", i, "必需输入", builder.estimate(
                system + [state.message()] + current[:i], tools))
        try:
            builder.build(history, tools)
        except ContextBudgetExceeded:
            print("原始记录复现 ContextBudgetExceeded")
        else:
            raise AssertionError("本次日志未复现超限")

        trial = copy.deepcopy(history)
        save, = [c["function"] for c in trial[-3]["tool_calls"]
                 if c["function"]["name"] == "save_plan"]
        raw = save["arguments"]
        args = json.loads(raw)
        new = json.dumps(args, ensure_ascii=False)
        assert json.loads(new) == args
        assert args["text"] == json.loads(trial[-1]["content"])["text"]
        assert args["text"] == (RUN / "itinerary.md").read_text("utf8")
        print("save_plan 参数字符数", len(raw), "→", len(new))
        save["arguments"] = new
        view, diag = builder.build(trial, tools)
        assert state.message() in view and view[-1] == history[-1]
        print("仅重编码 save_plan 参数", diag)
        print("剩余参考 token", builder.limit - diag["estimated_tokens"])
        print("仅验证本地组装，无线上回复或计费结论。")


if __name__ == "__main__":
    main()
