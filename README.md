# 浮瓷 · 儿童漂浮拼件回收槽沉降分层

槲湾科学馆的漂浮拼件台每天要把小教具按组回收入盒。纸单只数数量，浅区里找不到的件可能在深区，有时拿邻组同形件凑齐。本服务按有独立编号的拼件测深，用浅、深分层指导查找，再由管理员核对所有应回件和归槽。水深、拼件和试测数据均为离线合成。

| 模块 | 工作 |
|---|---|
| 回收槽和拼件组 | 固定水深、拼件组和独立编号。 |
| 水深记录 | 用已标定槽的历史测量估计两个沉降峰，把每个现场件标浅、深或中间复查。 |
| 托盘盘点 | 比对件号及归槽，缺件或分错槽均留下未完成记录。 |
| 逐件封存 | 找到一件即验槽封存，剩下的接着找；每件入水后的多次测深按独立读数合判，用原槽模型和分区门槛，浅深先验只算一次。 |
| 回收凭证 | 最新深度轮次里全件齐号、归槽正确后才能签发；或逐件流程里全组封齐后签发。 |

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

网关 `http://127.0.0.1:18511`，直连 `19511`，数据库 `18011`。通过 `GET /openapi.json` 查接口。三类账号通过 `POST /auth/login` 获取 JWT，viewer、operator、admin 密码为 `viewer-hexin-demo`、`operator-hexin-demo`、`admin-hexin-demo`。viewer 查询，operator 送深度，admin 独立盘点和审计。

1. 08:50 找到 `SCI-TANK-40` 的 `FLOAT-GROUP-8`，清单应有六个编号。
2. 09:10 从 `science-tank82-round-a.csv` 记录五个测深点。
3. 09:20 工作进程拟合两种深度分布，管理员先盘点五件，确认缺件。
4. 09:40 找回第六件，在 37 cm 深处，提交新测深轮次，旧轮停止盘点。
5. 09:55 把一件浅区件错放深区时，返回错槽。
6. 10:10 托盘所有六件齐号且对应槽位正确，签发凭证。

回收槽读数除以槽深，浅、深三角分量支持区间分别为 0–0.72 和 0.28–1。EM 交替算样本归属及权重，对每个分量在支持内边界和实测候选点中最大化加权似然，更新众数。收敛后用归属概率 0.68 判定两侧，中间不确定点单列。至少要求 24 个历史样本，演示有种子 82 的 160 个。

接口为 `GET /float-groups`、`GET /float-groups/{id}`、`POST /float-groups/{id}/rounds`、`GET /depth-rounds/{id}` 和 `POST /depth-rounds/{id}/tallies`。角色定义在 `core/access.py`、`migrations/001_core.sql` 和路由。水深区、托盘和轮次状态见 `domain/contracts.py`、`domain/depth_rounds.py`、`domain/trays.py`，以及 `migrations/020_depth_rounds.sql`、`030_tray_counts.sql`。五服务为 Nginx、FastAPI、NumPy worker、PostgreSQL、Redis。以 `.env.example` 配置，机外部署换独立凭据。用 `docker compose down -v --remove-orphans` 清理样本。MIT License。

## 逐件验槽封存

整轮盘点之外，也可以找到一件就验槽封存，剩下的接着找。operator 用 `POST /float-groups/{id}/readings` 送某件入水后的测深（可多次、可分批），同一趟开放行程自动归并；每件入水后的多次测深按独立读数合判，用原槽模型和 0.68 分区门槛，浅深先验只算一次。admin 用 `POST /float-groups/{id}/seals` 验槽封存：托盘槽位与判定分区一致才封，封好的件留当时的分区和测深快照。`POST /float-groups/{id}/unseals` 拆封返槽后该件开新趟重新测深；晚到的旧测深记录带 `trip_id` 提交，仍归原来那趟，不改封存。全组封齐后 admin 用 `POST /float-groups/{id}/certificate` 签凭证。拆封和签发并发时按组串行：先拆就等那件重新封存，先签的组保持封存、拒绝再拆。`GET /float-groups/{id}/certificate` 可核对凭证用到的各件测深和分区，`GET /float-groups/{id}/trips`、`GET /float-groups/{id}/seals` 查行程与封存现状。表结构见 `migrations/050_piece_seals.sql`，逻辑在 `domain/sealing.py`、`domain/seal_routes.py`，合判在 `domain/triangle_em.py` 的 `combine`。
