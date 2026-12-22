"""实验 3-4：本地计算共同前缀，再单独核对教材的服务记录。无网络请求。"""
from itertools import groupby, pairwise
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4] / "how-agentic"
LAB = ROOT / "code/chapter03/3-4_prefix_cache"
sys.path.insert(0, str(LAB))
from experiment import compact, lcp_bytes, messages, read, schedule


def main():
    corpus = (LAB / "corpus.txt").read_text(encoding="utf-8")
    order = schedule(read(LAB / "protocol.json"), "development", "offline")
    print(f"本机组装 {len(order)} 个请求，未发送。比较相邻 messages 的 UTF-8 共同前缀字节数。")
    for _, items in groupby(order, key=lambda x: x["namespace"]):
        group = list(items)
        layout = group[0]["layout"]
        rows = [messages(corpus, layout, item["marker"]) for item in group]
        lengths = [lcp_bytes(a, b) for a, b in pairwise(rows)]
        total = len(compact(rows[0]).encode("utf-8"))
        print(layout, group[0]["condition"], [x["marker"] for x in group],
              "共同字节", lengths, "首条总字节", total)

    print("\n教材独立记录（8 次真实请求，与本机 16 条布局演示分开）")
    path = Path(__file__).parent / "textbook-measurements.json"
    for row in read(path)["results"]:
        usage = row["usage"]
        hit = usage.get("prompt_cache_hit_tokens")
        n = usage["prompt_tokens"]
        ok = row["expected"] == row["answer"]
        if hit is None:
            rate = "未提供"
        elif hit + usage["prompt_cache_miss_tokens"] != n or not n:
            rate = "计量异常"
        else:
            rate = f"{hit}/{n} = {hit/n:.1%}"
        print(row["layout"], row["expected"], "回答正确", ok, rate,
              f'{row["elapsed_seconds"]:.3f} 秒')


if __name__ == "__main__":
    main()
