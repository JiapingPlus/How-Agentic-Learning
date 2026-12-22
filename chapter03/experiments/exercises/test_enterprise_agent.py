import unittest
from dataclasses import replace
import enterprise_agent as a


class TestContext(unittest.TestCase):
    def test_answer(self):
        r = a.build(a.STAFF, a.TRIP)
        self.assertEqual(r["status"], "已核对")
        self.assertIn("500 元", r["answer"][0])
        self.assertIn("预订前", r["answer"][1])
        self.assertLessEqual(r["estimate"], 24800)
        for word in ("400 元", "管理层专用", "其他公司专用"):
            self.assertNotIn(word, str(r))

    def test_changed_city(self):
        self.assertEqual(a.build(a.STAFF, replace(a.TRIP, city="上海"))["status"], "待核实")

    def test_missing_date(self):
        self.assertEqual(a.build(a.STAFF, replace(a.TRIP, day=""))["status"], "追问")

    def test_expiry(self):
        self.assertEqual(a.build(a.STAFF, replace(a.TRIP, day="2027-01-01"))["status"], "待核实")

    def test_conflict(self):
        docs = a.DOCS + (a.example("其他§4", "住宿", "600 元"),)
        self.assertEqual(a.build(a.STAFF, a.TRIP, docs)["status"], "待核实")

    def test_revocation(self):
        with self.assertRaises(LookupError):
            a.read_clause(("差旅§4", "v2"), a.DOCS, a.Access("示例公司", frozenset()), a.TRIP)

    def test_no_access(self):
        self.assertEqual(a.build(a.Access("其他", a.STAFF.groups), a.TRIP)["status"], "待核实")

    def test_turns(self):
        r = a.build(a.STAFF, a.TRIP, turns=[["旧轮" * 6000], ["最近一轮"]])
        self.assertEqual(r["payload"]["history"], [["最近一轮"]])

    def test_oversize(self):
        self.assertEqual(a.build(a.STAFF, a.TRIP, limit=7300)["status"], "超预算")
        self.assertEqual(a.build(a.STAFF, a.TRIP, question="过长" * 150)["status"], "超预算")


if __name__ == "__main__":
    unittest.main()
