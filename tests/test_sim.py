"""仿真核心的单元测试。运行：python -m unittest discover -s tests -v"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sim import Sim  # noqa: E402


def build():
    # 5x5 地图，起点 (1,1)，右侧 (2,1) 是障碍，无检查点
    return Sim(width=5, height=5, start=(1, 1), obstacles=[(2, 1)])


def build_cp():
    # 5x5 空地图，起点 (1,1)，检查点 A(2,1) B(4,1)
    return Sim(width=5, height=5, start=(1, 1), obstacles=[], checkpoints=[(2, 1), (4, 1)])


class TestSim(unittest.TestCase):
    # ---------- 基础行为（无检查点） ----------
    def test_initial_state(self):
        s = build()
        d = s.to_dict()
        self.assertEqual(d["robot"], {"x": 1, "y": 1})
        self.assertEqual(d["status"], "not_started")
        self.assertEqual(len(d["rounds"]), 0)

    def test_normal_move(self):
        s = build()
        r = s.move("down")
        self.assertTrue(r["ok"])
        self.assertEqual(r["robot"], {"x": 1, "y": 2})
        self.assertEqual(r["reason"], "ok")

    def test_blocked_by_obstacle(self):
        s = build()
        r = s.move("right")
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "blocked")
        self.assertEqual(r["robot"], {"x": 1, "y": 1})

    def test_out_of_bounds(self):
        s = build()
        r1 = s.move("up")           # (1,1) -> (1,0) 合法
        self.assertTrue(r1["ok"])
        r2 = s.move("up")           # (1,0) -> (1,-1) 越界
        self.assertFalse(r2["ok"])
        self.assertEqual(r2["reason"], "out_of_bounds")
        self.assertEqual(r2["robot"], {"x": 1, "y": 0})

    def test_invalid_direction(self):
        s = build()
        r = s.move("northeast")
        self.assertFalse(r["ok"])
        self.assertEqual(r["reason"], "invalid_direction")

    def test_round_completion_without_checkpoints(self):
        s = build()
        s.move("down")
        r = s.move("up")
        self.assertTrue(r["round_completed"])
        self.assertEqual(len(r["rounds"]), 1)
        self.assertEqual(r["rounds"][0]["round"], 1)

    def test_staying_at_start_does_not_complete(self):
        s = build()
        s.to_dict()
        s.to_dict()
        self.assertEqual(len(s.rounds), 0)
        s.move("down")
        s.move("up")
        s.to_dict()
        self.assertEqual(len(s.rounds), 1)

    def test_invalid_move_does_not_complete(self):
        s = build()
        s.move("down")
        s.move("right"); s.move("right")
        s.move("down"); s.move("down"); s.move("down")
        r = s.move("down")
        self.assertFalse(r["ok"])
        self.assertFalse(r["round_completed"])
        self.assertEqual(len(s.rounds), 0)

    # ---------- 检查点 ----------
    def test_checkpoint_hit(self):
        s = build_cp()
        r = s.move("right")         # 进入 A(2,1)
        self.assertEqual(r["checkpoint_hit"], "A")
        self.assertEqual(r["progress"], {"visited": 1, "total": 2})
        d = s.to_dict()
        self.assertTrue(d["checkpoints"][0]["visited"])
        self.assertFalse(d["checkpoints"][1]["visited"])

    def test_round_requires_all_checkpoints(self):
        s = build_cp()
        s.move("right")             # 到 A
        r = s.move("left")          # 回起点，但只巡检了 A
        self.assertFalse(r["round_completed"])
        self.assertTrue(r["returned_incomplete"])
        self.assertEqual(len(s.rounds), 0)

        # 继续出去补 B，已巡检的 A 仍然保留
        s.move("right"); s.move("right")   # (2,1) -> (3,1)
        r = s.move("right")                # (4,1) B
        self.assertEqual(r["checkpoint_hit"], "B")
        self.assertEqual(r["progress"], {"visited": 2, "total": 2})

        s.move("left"); s.move("left")   # (3,1) -> (2,1)
        r = s.move("left")               # 回到起点 (1,1)
        self.assertTrue(r["round_completed"])
        self.assertEqual(len(s.rounds), 1)
        self.assertEqual(s.rounds[0]["checkpoints"], 2)

    def test_checkpoint_not_counted_twice(self):
        s = build_cp()
        s.move("right")             # A
        s.move("left")              # 回起点（未完成）
        r = s.move("right")         # 再次进入 A
        self.assertIsNone(r["checkpoint_hit"])
        self.assertEqual(r["progress"], {"visited": 1, "total": 2})

    def test_visited_resets_after_round(self):
        s = build_cp()
        s.move("right"); s.move("right"); s.move("right")   # A -> B
        s.move("left"); s.move("left"); s.move("left")      # 回起点完成
        self.assertEqual(len(s.rounds), 1)
        self.assertEqual(s.to_dict()["progress"], {"visited": 0, "total": 2})

    def test_checkpoint_blocked_by_obstacle(self):
        # 检查点就在障碍后面，走不过去时不能算巡检
        s = Sim(width=5, height=5, start=(1, 1), obstacles=[(2, 1)], checkpoints=[(2, 1)])
        r = s.move("right")
        self.assertFalse(r["ok"])
        self.assertIsNone(r["checkpoint_hit"])
        self.assertEqual(s.to_dict()["progress"], {"visited": 0, "total": 1})


if __name__ == "__main__":
    unittest.main()