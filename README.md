# 实验记录协作台

实验室人员协同管理实验方案、试剂配制批次和观测记录，按项目归属核对实验结论。

界面使用 Vue 3 + Vite + TypeScript，服务使用 FastAPI（Python）。
两边各自独立启动，前端 dev server 已关掉自动打开页面，启动后按终端打印的地址手工打开。

## 目录结构

```text
.
├── frontend/                 Vue 3 + Vite + TypeScript 前端
│   ├── src/views/WorkbenchView.vue|tsx  全部模块共享工作台
│   ├── src/data/modules.ts              18个业务模块配置
│   ├── src/api/              统一请求封装
│   └── vite.config.ts        dev server 配置（open: false）
├── backend/                  FastAPI（Python） 后端
│   ├── app/routers/resource.py  通用查询/导出/登记/动作接口
│   ├── app/services/<key>.py    每个模块独立领域逻辑
│   ├── app/services/base.py     共享服务骨架
│   └── app/store.py          内存数据仓库与示例数据
├── .gitignore
└── docker-compose.yml
```

## 启动

### 后端

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./run.sh
```

健康检查：`curl http://127.0.0.1:8000/api/health`

### 前端

```bash
cd frontend
npm ci
npm run dev
```

前端默认监听 `http://127.0.0.1:5173/`，dev server 不会自动打开浏览器，
需要自己访问。`/api` 由 vite 代理到后端 `http://127.0.0.1:8000`。

## 业务模块

| 模块 | 目录 | 业务对象 | 主要字段 |
| --- | --- | --- | --- |
| 实验项目 | `project` | 实验项目 | 项目名称、立项日期、研究目标 |
| 实验方案 | `protocol` | 实验方案 | 方案编号、方案版本、适用范围 |
| 试剂配制 | `reagent` | 试剂配制 | 试剂名称、配制日期、批次编号 |
| 样本登记 | `sample` | 样本 | 样本编号、样本类型、采集日期 |
| 观测记录 | `observation` | 观测记录 | 观测时间、观测指标、测量数值 |
| 仪器校准 | `instrument` | 仪器校准 | 仪器名称、校准日期、校准结果 |
| 实验结论 | `conclusion` | 实验结论 | 结论编号、关联方案、结论摘要 |
| 偏差记录 | `deviation` | 偏差记录 | 偏差描述、发现时间、影响评估 |
| 温控日志 | `temperature` | 温控日志 | 记录时间、设定温度、实际温度 |
| 耗材领用 | `consumable` | 耗材领用 | 耗材名称、领用数量、领用日期 |
| 标本制作 | `specimen` | 标本制作 | 标本编号、来源样本、制作方法 |
| 培养监测 | `culture` | 培养监测 | 培养基批号、接种日期、生长状态 |
| 灭菌记录 | `sterilization` | 灭菌记录 | 灭菌方法、灭菌温度、持续时间 |
| 溶液标定 | `solution` | 溶液标定 | 溶液名称、标定日期、标定浓度 |
| 检测方法 | `method` | 检测方法 | 方法编号、方法来源、适用范围 |
| 方法验证 | `validation` | 方法验证 | 验证方法、验证参数、回收率值 |
| 废液处理 | `waste` | 废液处理 | 废液类型、产生日期、处理方式 |
| 安全巡检 | `safety` | 安全巡检 | 巡检日期、巡检区域、隐患描述 |
| 标准物质 | `reference` | 标准物质 | 物质名称、证书编号、定值日期 |
| 同行评审 | `review` | 同行评审 | 评审编号、评审意见、评审日期 |

## 约定

- 全部模块共享`frontend/src/views/WorkbenchView.vue|tsx`和一套资源路由。
- 各模块的校验和状态流转位于对应的服务文件中。
- 列表接口统一返回 `{ items, total, page, size }`，动作接口统一返回 `{ ok, message }`。
- 状态流转只允许在 `app/services` 里改，路由层不做业务判断。

## 结论审阅联（C-41 审阅档案）

实验结论页在通用清单之外，新增独立的「结论审阅联」视图（侧边栏 `/conclusion-review`），
并在 `/conclusion` 页顶部嵌入「结论审阅联 · 结论待审清单」同步面板。

核心口径：

- **同联快照**：一张审阅联在送审时锁定同一次的「结论摘要 + 方案版本 + 数据附件」，
  存于 `cr_docket` 集合的 `snapshot`；原案卷（`conclusion` 模块 C-41）后续改动不会回写旧联。
- **稿次独立**：同一结论编号 C-41 的旧稿 A（FA-C41 V2 + 附件 A，其中 A-2 平行样复核记录在途）
  与更正版 B（FA-C41 V3 + 附件 B）是两张联（`YL-C41-A` / `YL-C41-B`），
  各有独立领件回执（`LJ-C41-A-001` 等，含恢复令牌）。
- **幂等送审**：相同 `idempotency_key` 或相同快照指纹的重复提交（含重试）只复用同一张联，
  并记录「提交重试」事件；内容不同的新稿一定生成新联。
- **领件恢复**：评审员在领件视图领取后生成回执令牌；刷新/重新联网后用
  `GET /api/conclusion-review/claims/by-token/{token}` 恢复原稿、已读进度与回执。
- **缺件明示**：快照中 `available=false` 或状态为在途/缺失的附件进入 `missing_attachments`，
  视图逐项给出编号与名称（如「附件A-2：平行样复核记录.pdf（在途）」）。
- **结论同步**：评审在回执上提交「通过 / 退回补件」（可逐项列退回材料），
  联状态与 `latest_verdict` 写入聚合；`GET /api/conclusion-review/board` 的
  `conclusions[].drafts[]` 把结果按稿次同步到结论待审清单——针对旧稿 A 的退回不会落到新稿 B，
  新稿在退回后仍可被下一次领取。
- **负责人补件**：`POST /api/conclusion-review/conclusions/{结论编号}/supplements`
  在原案卷追加补交附件与补交记录，并在对应（最近被退回的）联上留痕；旧联快照保持送审时模样。

主要接口（前缀 `/api/conclusion-review`，路由先于通用 `/api/{module}` 注册）：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/board` | 结论待审清单聚合（案卷、各稿次联、回执、退回、事件） |
| GET | `/dockets` | 审阅联列表（可按 conclusion_no/status/keyword 过滤、分页） |
| POST | `/submissions` | 送审/重试（幂等去重，返回 `duplicated` 与联） |
| GET | `/dockets/{id}` | 联详情（冻结快照 + 缺件清单 + 回执 + 流转事件） |
| POST | `/dockets/{id}/claims` | 领取签收，生成领件回执 |
| GET | `/claims` | 回执列表（可按 reviewer/docket_id/conclusion_no 过滤） |
| GET | `/claims/by-token/{token}` | 凭回执令牌断线恢复原稿 |
| POST | `/dockets/{id}/claims/{cid}/progress` | 保存附件已读进度 |
| POST | `/dockets/{id}/claims/{cid}/verdict` | 提交通过 / 退回补件 |
| POST | `/conclusions/{no}/supplements` | 负责人回原案卷补交附件 |
| POST | `/demo/reset-c41` | 恢复 C-41 题面开场场景 |

领域逻辑在 `backend/app/services/review_docket.py`，标准场景数据在
`backend/app/review_scenario.py`；端到端不变量测试见
`backend/tests/test_review_docket.py`（9 个用例，使用临时 sqlite 隔离）。
前端入口为 `frontend/src/views/ReviewDocketView.vue` 与
`frontend/src/components/ReviewDocketDetail.vue`，结论页面板为
`frontend/src/views/conclusion/ConclusionReviewPanel.vue`。
