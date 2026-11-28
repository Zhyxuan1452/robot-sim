# 智能巡检机器人 · 二维仿真

基于 Web 的二维网格巡检仿真：用网页按钮（或方向键）控制机器人逐格移动，
遇到障碍物或地图边界时留在原位并返回受阻原因。

机器人必须**依次走过全部巡检点（A/B/C）**，再**返回起点**，才算完成一轮巡检。

## 在线演示

> 待公布：公网部署完成后，培训工作组会提供演示域名，届时补充到这里。

`（待补充）https://...`

## 镜像地址

```
docker.io/zhyxuan1452/robot-sim:latest
```

一键运行：

```bash
docker run -d -p 8080:8080 --name robot-sim zhyxuan1452/robot-sim:latest
```

打开 <http://localhost:8080>。

停止并清理：

```bash
docker stop robot-sim && docker rm robot-sim
```

## 快速开始（本地开发）

### 方式一：Docker Compose

```bash
docker compose up --build -d
```

### 方式二：本地 Python

```bash
pip install -r requirements.txt
python app.py
```

## 使用说明

1. 页面左侧是 10×10 地图：深灰色方块是**障碍物**，虚线框是**起点**，黄框字母是**巡检点**，蓝色圆点是**机器人**。
2. 用方向键或右侧「上/下/左/右」按钮移动，每按一次走一格。
3. 撞到障碍物或地图边界：位置不变，页面提示「移动受阻」。
4. 走到巡检点格子上：该巡检点变成绿色，进度 +1（同一巡检点不会重复计数）。
5. 巡检点**全部变绿**后回到起点：完成一轮，记录列表新增「第 N 轮 + 完成时间 + 巡检点数」。
6. 巡检点没走完就回起点：提示"还有 N 个未完成，本轮不计"，**已巡检的进度保留**，可以继续出去补。
7. 停在起点不动、刷新页面、无效移动，都不会重复计数。

## API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/state` | 返回地图、机器人位置、起点、状态、巡检点列表、巡检进度、轮次记录 |
| POST | `/api/move` | 请求体 `{"dir":"up|down|left|right"}` |
| GET | `/health` | 健康检查，返回 `{"status":"ok"}` |

`/api/state` 关键字段：

```json
{
  "robot": {"x": 1, "y": 1},
  "start": {"x": 1, "y": 1},
  "status": "not_started",
  "checkpoints": [
    {"id": "A", "x": 3, "y": 3, "visited": false},
    {"id": "B", "x": 7, "y": 3, "visited": false},
    {"id": "C", "x": 5, "y": 8, "visited": false}
  ],
  "progress": {"visited": 0, "total": 3},
  "rounds": []
}
```

`/api/move` 返回示例：

```json
{
  "ok": true,
  "reason": "ok",
  "round_completed": false,
  "returned_incomplete": false,
  "checkpoint_hit": "A",
  "robot": {"x": 3, "y": 3},
  "progress": {"visited": 1, "total": 3},
  "rounds": []
}
```

字段含义：

| 字段 | 说明 |
|---|---|
| `reason` | `ok` / `blocked` / `out_of_bounds` / `invalid_direction` |
| `checkpoint_hit` | 本次移动是否首次到达某个巡检点，是则返回其编号，否则 `null` |
| `round_completed` | 本次移动是否完成一轮 |
| `returned_incomplete` | 是否"回到起点但巡检点没走完" |
| `progress` | 当前轮已巡检 / 应巡检数量 |

## 架构

```
浏览器（Canvas 渲染 + 按钮）
        │  POST /api/move
        ▼
   app.py（Flask 路由，只转发）
        │  调用
        ▼
   sim.py（地图 + 机器人 + 移动规则 + 巡检点 + 轮次状态机）
```

**约定**：能不能进入某个格子、能不能算完成一轮，只由 `sim.py` 判断；
前端只渲染后端返回的状态。状态保存在内存中，进程重启后轮次记录会清空。

## 目录结构

```
robot-sim/
├── app.py                       # HTTP 层
├── sim.py                       # 仿真核心（唯一规则来源）
├── static/index.html            # 前端页面
├── tests/test_sim.py            # 单元测试（13 个用例）
├── docs/需求.md                  # 需求与验收标准
├── Dockerfile
├── docker-compose.yml
├── .github/workflows/ci.yml     # 测试 + 构建检查
├── .github/workflows/publish.yml# 构建并推送到 Docker Hub
└── README.md
```

## 测试

```bash
python -m unittest discover -s tests -v
```

预期：`Ran 13 tests ... OK`

## CI / CD

- `ci`：每次推送运行单元测试，并构建镜像、启动容器做健康检查
- `publish`：推送 `main` 后自动构建并发布镜像到 Docker Hub

## 已知限制

- 状态保存在内存，重启即丢失。
- 单实例部署，不支持多用户各自独立的机器人状态。
- 巡检点位置固定写在 `app.py` 中，暂不支持通过界面配置。
- 尚未实现自动寻路（BFS），仍为手动控制。