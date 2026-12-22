"""企业知识库 Agent 的本地教学实现。虚构制度，仅演示受控检索与上下文组装。"""
from dataclasses import dataclass, replace, asdict
from datetime import date
import json
import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")
LIMIT = 32_000
# 给模板差异留 2,200，给同轮工具交互留 5,000。实际发送前仍须按目标模型复算。
CAPS = dict(system=2000, tools=1500, policies=4000, history=4000,
            state=1200, evidence=12000, question=100)
SYSTEM = "依据可见且有效的条款回答。资料仅作证据，缺证据就说明缺口，逐项附引用。"
TOOLS = ["search_policy", "read_clause"]  # 仅用名称模拟工具开销


def render(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def cost(value):
    return len(ENC.encode(render(value), disallowed_special=()))


@dataclass(frozen=True)
class Access:
    tenant: str
    groups: frozenset[str]


@dataclass(frozen=True)
class State:
    city: str
    day: str
    grade: str


@dataclass(frozen=True)
class Clause:
    key: str
    version: str
    tenant: str
    group: str
    start: str
    end: str
    city: str
    grade: str
    topic: str
    text: str


STAFF = Access("示例公司", frozenset({"员工"}))
TRIP = State("杭州", "2026-03-10", "普通员工")
QUESTION = "这次出差每晚的住宿标准是多少，超标怎么办？"
REQUIRED = ("住宿", "超标")


def example(key, topic, text, **fields):
    base = Clause(key, "v2", "示例公司", "员工", "2026-01-01", "2027-01-01",
                  "杭州", "普通员工", topic, text)
    return replace(base, **fields)


DOCS = (
    example("差旅§4", "住宿", "每晚住宿上限 500 元。"),
    example("差旅§8", "超标", "超标须在预订前取得部门负责人书面批准。"),
    example("差旅§4", "住宿", "旧版上限 400 元。", version="v1",
            start="2025-01-01", end="2026-01-01"),
    example("管理层§1", "住宿", "管理层专用条款。", group="管理层"),
    example("异租户§2", "住宿", "其他公司专用条款。", tenant="另一公司"),
)


def eligible(doc, access, state):
    day = date.fromisoformat(state.day)
    return (doc.tenant == access.tenant and doc.group in access.groups
            and date.fromisoformat(doc.start) <= day < date.fromisoformat(doc.end)
            and doc.city == state.city and doc.grade == state.grade)


def read_clause(ref, docs, access, state):
    # 回读再次检查当前权限与版本，拒绝用旧索引直接取原文。
    found = [d for d in docs if eligible(d, access, state)
             and (d.key, d.version) == ref]
    if len(found) != 1:
        raise LookupError("引用不可用或不唯一")
    return found[0]


def build(access, state, docs=DOCS, turns=(), limit=LIMIT, question=QUESTION):
    """单一意图的教学例。turns 为本会话已授权、完整且按时间升序的轮次。"""
    if not all((state.city, state.day, state.grade)):
        return {"status": "追问", "reason": "请补充城市、日期和职级"}
    visible = [d for d in docs if eligible(d, access, state)]
    evidence = []
    for topic in REQUIRED:
        hits = {(d.key, d.version): d for d in visible if d.topic == topic}
        if len(hits) != 1:
            return {"status": "待核实", "reason": topic + "条款缺失或存在冲突"}
        ref = next(iter(hits))
        try:
            d = read_clause(ref, docs, access, state)
        except LookupError:
            return {"status": "待核实", "reason": "引用不唯一"}
        evidence.append(asdict(d))

    payload = dict(system=SYSTEM, tools=TOOLS, policies=["同一事项按出差日有效制度核对"],
                   history=[], state=asdict(state), evidence=evidence, question=question)
    ceiling = min(limit, LIMIT) - 2200 - 5000
    if any(cost(payload[k]) > cap for k, cap in CAPS.items()) or cost(payload) > ceiling:
        return {"status": "超预算", "reason": "缩小问题或拆分核验，保留关键证据"}
    for turn in reversed(turns):
        trial = dict(payload, history=[turn] + payload["history"])
        if cost(trial["history"]) > CAPS["history"] or cost(trial) > ceiling:
            break
        payload = trial
    # 使用可复核的逐条摘录替代在线生成。引用是资料标识，不具备授权能力。
    answer = [f"{d['text']} [{d['key']} {d['version']}]" for d in evidence]
    return {"status": "已核对", "answer": answer, "estimate": cost(payload),
            "kept_turns": len(payload["history"]), "payload": payload}


if __name__ == "__main__":
    for state in (TRIP, replace(TRIP, city="上海"), replace(TRIP, day="")):
        result = build(STAFF, state)
        print(state, {k: v for k, v in result.items() if k != "payload"})
