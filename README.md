# 绳轴 · 户外写字板绑带绳结松脱复演

水藤公益识字队在桌面缩比夹板上练习夹持纸片。原流程用纸勾记绳结，第一次没掉不代表第二个人也扎紧，外观相似的绳套也可能混袋。系统记录夹板规格、绳套编号、两次模拟拉绳结果和可使用的实物套件。数据为批量合成，适用于缩比教具的离线演示。

| 环节 | 工作 |
|---|---|
| 夹板与绳套 | 核对卡套孔径与实际编号。 |
| 初演 | 采绳结、绳尾、延伸量和峰值，worker 预测模拟松脱。 |
| 独立复演 | 另一个账号在同绳套同结型下重复。松脱风险要求重系，重复整个轮次。 |
| 教具装袋 | 独立人员引用最新合格复演，分配同一实际绳套，存档袋号。 |

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

网关 `http://127.0.0.1:18507`，直连 `19507`，PostgreSQL `18007`，接口 `GET /openapi.json`。通过 `POST /auth/login` 登录 viewer、operator、admin，演示密码为 `viewer-hexin-demo`、`operator-hexin-demo`、`admin-hexin-demo`。viewer 查阅，operator 初演，admin 独立复演、打包和审计。

1. 08:40 在 `LIT-BOARD-6` 领 `CORD-6A`，拒绝孔径不合的 8 mm 绳套。
2. 09:05 初演导入 `board6-primary.csv`，绳尾 46 mm，延伸 0.6，预测稳定。
3. 09:15 复演换错到 `CORD-6B`，因序列号不同被拒。
4. 09:25 复演同套但延伸至 8.2，判定需重系。保留初演和失败复演。
5. 09:45 操作员换结型开启第二轮，46–49 mm 绳尾稳定，主管以同结再模拟。
6. 10:20 主管签袋 `BAG-78`，原绳套转已分配。

模型把三个结型独热编码，加入绳尾、延伸和峰值。AdaBoost 拟合深度 1 的树桩，种子 78，65 个估计器，学习率 0.65。训练至少 36 条且同时包含稳定和松脱，演示共有 160 条。输出预测类别、松脱概率与训练量。两次验证必须同种结且绑定同一件物料。

HTTP API 为 `GET /boards`、`GET /cord-sleeves`、`POST /board-trials`、`POST /board-trials/{id}/primary`、`POST /board-trials/{id}/witness`、`GET /pull-replays/{id}`、`POST /board-trials/{id}/pack`、`POST /board-trials/{id}/precision`、`POST /board-trials/{id}/recalculate`、`GET /board-trials/{id}/kit`。角色见 `core/access.py`、`migrations/001_core.sql` 与路由。轮次、结型及阶段见 `domain/contracts.py`、`domain/replays.py`、`migrations/020_knot_archive.sql` 和 `030_rehearsals.sql`。五服务为 Nginx、FastAPI、scikit-learn worker、PostgreSQL 和 Redis。配置在 `.env.example`，机外部署启用独立凭据。本地重置用 `docker compose down -v --remove-orphans`。MIT License。

拉绳表按仪表精度（`board_trials.precision_mm`，默认 0.1 mm，可用 `instrument_precision` 等字段在建轮时指定）四舍五入延伸量；读数还原出 `extension_mm ± 精度/2` 的区间，区间内任一点被判松脱即整条读数判稳不过、需重系。独立复演沿用初演送判时携带的训练样本，两次读数都须在该样本上判稳才可签袋。更正精度会推进 `precision_revision`，未装袋的旧判定立即失效并按原始读数重算；已有读数在队列中重算，已算成的同版判定直接复用，失败的重算可由 `/recalculate` 重试，来自旧精度的迟到判定按 `judged_revision` 拒收。已装袋的袋体把签袋时的判定、训练样本摘要和两次判松区间固化在 `teaching_kits.signed_decision`，`GET /board-trials/{id}/kit` 据此复核而不受后续精度更正影响；`GET /board-trials/{id}` 的 `readings` 分别给出两次读数的判松延伸量区间。
