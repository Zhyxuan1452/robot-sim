"""仿真核心：地图、机器人、移动规则、巡检点、轮次。

这一层是唯一判断"能不能进入某个格子"的地方。
前端和 API 只负责转发与展示。
"""
import time

DIRS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


class Sim:
    def __init__(self, width=10, height=10, start=(1, 1), obstacles=None, checkpoints=None):
        self.w = width
        self.h = height
        self.start = (start[0], start[1])
        self.obstacles = set((x, y) for x, y in (obstacles or []))
        self.checkpoints = [(x, y) for x, y in (checkpoints or [])]
        self.pos = [start[0], start[1]]
        self.left_start = False   # 本轮是否已经成功离开过起点
        self.visited = set()      # 本轮已巡检的检查点下标
        self.rounds = []

    # ---------- 查询 ----------
    def _pos(self):
        return {"robot": {"x": self.pos[0], "y": self.pos[1]}}

    def _progress(self):
        return {"visited": len(self.visited), "total": len(self.checkpoints)}

    def _checkpoint_payload(self):
        return [
            {"id": chr(65 + i), "x": x, "y": y, "visited": i in self.visited}
            for i, (x, y) in enumerate(self.checkpoints)
        ]

    def to_dict(self):
        return {
            "map": {
                "width": self.w,
                "height": self.h,
                "obstacles": sorted([list(o) for o in self.obstacles]),
            },
            "robot": {"x": self.pos[0], "y": self.pos[1]},
            "start": {"x": self.start[0], "y": self.start[1]},
            "status": "away" if self.left_start else "not_started",
            "checkpoints": self._checkpoint_payload(),
            "progress": self._progress(),
            "rounds": self.rounds,
        }

    # ---------- 行为 ----------
    def move(self, direction):
        base = {"ok": False, "round_completed": False,
                "returned_incomplete": False, "checkpoint_hit": None,
                **self._pos()}

        if direction not in DIRS:
            return {**base, "reason": "invalid_direction"}

        dx, dy = DIRS[direction]
        nx, ny = self.pos[0] + dx, self.pos[1] + dy

        # 边界
        if not (0 <= nx < self.w and 0 <= ny < self.h):
            return {**base, "reason": "out_of_bounds"}

        # 障碍物
        if (nx, ny) in self.obstacles:
            return {**base, "reason": "blocked"}

        # 合法移动
        self.pos = [nx, ny]
        target = (nx, ny)

        # 踩到尚未巡检的检查点
        hit = None
        for i, cp in enumerate(self.checkpoints):
            if cp == target and i not in self.visited:
                self.visited.add(i)
                hit = chr(65 + i)

        completed = False
        returned_incomplete = False

        if target != self.start:
            self.left_start = True
        elif self.left_start:
            if len(self.visited) == len(self.checkpoints):
                # 检查点全部巡检完，并且回到起点 -> 完成一轮
                self.left_start = False
                done = len(self.visited)
                self.visited.clear()
                self.rounds.append({
                    "round": len(self.rounds) + 1,
                    "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "checkpoints": done,
                })
                completed = True
            else:
                # 回到起点但漏了检查点：不算一轮，已巡检的保留
                self.left_start = False
                returned_incomplete = True

        return {
            "ok": True,
            "reason": "ok",
            "round_completed": completed,
            "returned_incomplete": returned_incomplete,
            "checkpoint_hit": hit,
            **self._pos(),
            "progress": self._progress(),
            "rounds": self.rounds,
        }