"""只读核对第四章归档。使用标准库，不调用模型。"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check():
    if not __debug__:
        raise RuntimeError("请去掉 -O 参数，保留断言检查")
    a, b, c = [ROOT / f"4-{i}" for i in range(1, 4)]
    ranks = []
    for record in read(a / "result.json")["records"]:
        row = {}
        for mode, hits in record["rankings"].items():
            assert len(hits) == 3
            row[mode] = next((i for i, h in enumerate(hits, 1)
                              if "龙井村" in h["text"]), None)
        ranks.append(row)
    assert ranks == [dict(lexical=1, dense=1, hybrid=1),
                     dict(lexical=None, dense=1, hybrid=2)]
    print("4-1 龙井村首次出现的名次（None 表示前三名未出现）", ranks)

    rag, turns = [read(folder / "transcript.json") for folder in (b, c)]
    assert len(rag) == 3 and len(turns) == 9
    for folder, records in [(b, rag), (c, turns)]:
        for record in records:
            for h in record["evidence"]:
                doc = (folder / "knowledge" / h["name"]).read_text(encoding="utf-8")
                assert doc[h["start"]:h["end"]] == h["text"], record["id"]
    requests = (b / "east_station/requests.jsonl").read_text(encoding="utf-8")
    assert "杭州东站，地址" in str(json.loads(requests.splitlines()[-1])["messages"])
    print("4-2 已核对证据区间，东站末次请求含站名。仍需人工审核回答。")

    assert turns[1]["question"] == turns[3]["question"]
    for i, place, interest in [(1, "龙井村", "茶文化"), (3, "富义仓", "历史建筑")]:
        assert turns[i]["new_session"] and place in turns[i]["answer"]
        before = turns[i]["before"]
        assert before["travel_interests"]["value"] == [interest]
        assert before["walk_km_per_day"]["value"] == 3
    assert not turns[-1]["candidates"]
    db = sqlite3.connect((c / "preferences.sqlite").as_uri() + "?mode=ro", uri=True)
    try:
        rows = db.execute("SELECT field, revision, value FROM preferences "
                          "WHERE user_id=? AND task_id=? ORDER BY field, revision",
                          ("reader", "hangzhou")).fetchall()
    finally:
        db.close()
    assert [(k, rev, json.loads(v)) for k, rev, v in rows] == [
        ("travel_interests", 1, ["茶文化"]), ("travel_interests", 2, ["历史建筑"]),
        ("walk_km_per_day", 1, 3), ("walk_km_per_day", 2, 2),
        ("walk_km_per_day", 3, None)]
    print("4-3 九轮对话、两次推荐及五条版本记录符合本次归档。")


if __name__ == "__main__":
    check()
