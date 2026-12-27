# 衣序 · 服装销售系统

基于 Spring Boot + Vue 3 的前后端分离服装销售系统，包含后台管理与前台商城，支持服装颜色/尺码多规格 SKU、库存扣减、订单状态机、模拟支付与销售统计；并集成基于 Python FastAPI 的只读导购 Agent。项目用于 Java 高级框架技术课程设计。

## 技术栈

- 后端：Java 21、Spring Boot 3.5.16、MyBatis-Plus 3.5.18.1、MySQL 8、JWT、BCrypt
- 前端：Vue 3、Vite、Element Plus、Pinia、Vue Router、Axios、ECharts
- Agent：Python、FastAPI、LangGraph、Chroma、本地 ONNX 嵌入、SQLAlchemy 2（异步）、httpx、OpenAI 兼容模型接口（tool calling）、SSE
- 结构：`demo/` 后端，`frontend/` 前端，`agent/` 导购 Agent，三个目录平级；`demo/docs/` 课程文档

## 功能模块

- 认证：商城用户注册/登录、管理员登录、JWT 鉴权、个人资料与密码修改
- 商品：两级分类、商品 SPU、颜色/尺码、SKU 矩阵、上下架、图片上传
- 商城：首页、搜索/分类筛选、商品详情、SKU 价格库存联动
- 购物车：同 SKU 合并、数量修改、勾选、失效商品标记
- 地址：收货地址 CRUD、默认地址
- 订单：预览、下单、库存条件扣减、订单快照、模拟支付、取消、确认收货
- 后台：商品/分类/订单/用户管理、发货、取消、重置密码、销售统计
- 统计：今日概览、按日/月销售趋势、品类销售额、热销商品 Top、订单状态分布
- 导购 Agent：登录后通过右下角「搭配顾问」对话找商品，支持预算/品类/颜色/尺码筛选、SKU 库存与商品详情查询、本人订单与物流查询；只读，不代替用户加购、下单或取消

## 目录结构

```
课设/
├── demo/                           # Spring Boot 后端
│   ├── sql/
│   │   ├── 01_schema.sql           # 建库建表
│   │   └── 02_data.sql             # 分类/商品/SKU 演示数据
│   ├── src/main/java/com/example/clothing/
│   ├── src/main/resources/
│   ├── docs/
│   │   ├── architecture.md         # 架构与实现说明
│   │   ├── er-diagram.md           # ER 图与表设计
│   │   ├── api.md                  # REST API 文档
│   │   ├── test-cases.md           # 测试用例与验证记录
│   │   └── demo-script.md          # 答辩演示脚本
│   └── uploads/                    # 运行期图片上传目录（gitignore）
├── frontend/                       # Vue 3 前端
│   ├── src/
│   └── public/images/seed/         # 演示商品 SVG
├── agent/                          # Python FastAPI 导购 Agent
│   ├── app/                        # LangGraph 工作流、指南检索、SSE 接口、Java 客户端、会话存储
│   ├── knowledge/                  # 店铺规则与通用购物指南（Markdown）
│   ├── tests/                      # pytest，使用假 Java 与脚本化模型
│   ├── requirements.txt
│   ├── .env.example                # 模型与数据库配置占位（真实 .env 不提交）
│   └── README.md                   # Agent 配置、接口、工具与限制
├── .gitignore
├── .gitmessage
└── README.md
```

## 快速开始

### 1. 准备数据库

确保 MySQL 8 已启动，然后执行：

```bash
mysql -u root -p --default-character-set=utf8mb4 < demo/sql/01_schema.sql
mysql -u root -p --default-character-set=utf8mb4 clothing_mall < demo/sql/02_data.sql
```

如果 `mysql` 不在 PATH，可使用 Navicat / IDEA Database 执行，或使用 MySQL 安装目录下的 `bin/mysql.exe`。

### 2. 配置后端

默认数据库账号为 `root/123456`，可在 `demo/src/main/resources/application.yml` 修改，或通过环境变量覆盖：

```bash
DB_USERNAME=root
DB_PASSWORD=123456
JWT_SECRET=your-own-secret-at-least-32-bytes
```

### 3. 启动后端

```bash
cd demo
mvnw.cmd spring-boot:run
```

后端地址：`http://localhost:8080`。

首次启动会自动：

- 创建演示账号 `admin/admin123`、`user/user123`；
- 如果订单表为空，生成 18 条历史演示订单，供仪表盘和统计演示使用；
- 生成一个演示收货地址。

可通过 `app.demo-data.enabled=false` 关闭演示订单生成。

### 4. 启动前端

另开一个终端：

```bash
cd frontend
npm install
npm run dev
```

前端地址：`http://localhost:5173`。

### 5. 演示账号

| 角色 | 账号 | 密码 | 入口 |
|---|---|---|---|
| 管理员 | admin | admin123 | `/admin/login` |
| 商城用户 | user | user123 | `/login` |

### 6. 启动导购 Agent

商城登录后右下角的「搭配顾问」由独立的 FastAPI 服务提供，只读查询商品、本人订单和物流，使用 OpenAI 兼容的模型接口。启动前需要 MySQL 和 Spring Boot 已运行，并准备一个支持 tool calling 的模型 API key。

```bash
cd agent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # 填入 LLM_API_KEY，必要时改 LLM_BASE_URL / LLM_MODEL
python -m app.rag.build   # 下载本地嵌入模型并构建指南索引
python -m uvicorn app.main:app --port 8001
```

- 指南索引只需在 `agent/knowledge/guides/` 改动后重建；服务不会在请求时下载模型。配置、建库和限制见 [agent/README.md](agent/README.md)。
- 服务地址 `http://127.0.0.1:8001`，健康检查 `GET /health` 返回 `{"status":"ok"}`；前端 Vite 已将 `/agent-api` 代理到该端口。
- 默认示例配置指向 DeepSeek（`deepseek-chat`）；更换供应商只需修改 `LLM_BASE_URL`、`LLM_MODEL` 和 `LLM_API_KEY`，模型需支持工具调用。
- 首次启动会在同一个数据库自动创建 `agent_*` 表，不修改业务表，不需要手工执行 SQL。店铺规则随代码加载，指南走本地 Chroma 检索；商品和订单事实仍只来自 Java 实时接口。
- 未启动 Agent 或未配置 key 不影响商城其余功能，只是助手返回不可用。
- `agent/.env` 已被 Git 忽略，不要提交，也不要放进打包压缩包；仓库里只有 `.env.example` 占位。

详细配置、接口、工具与限制见 [agent/README.md](agent/README.md)。

## 主要页面

- 商城：首页、全部商品、商品详情、购物车、结算、支付、我的订单、订单详情、收货地址
- 商城 Agent：登录后右下角「搭配顾问」悬浮入口，支持流式对话、商品/订单卡片跳转和历史会话（仅登录用户可见）
- 后台：仪表盘、商品管理、分类管理、订单管理、用户管理、销售统计

## 文档

- [架构与实现说明](demo/docs/architecture.md)
- [数据库 ER 图](demo/docs/er-diagram.md)
- [REST API 文档](demo/docs/api.md)
- [测试用例与验证记录](demo/docs/test-cases.md)
- [答辩演示脚本](demo/docs/demo-script.md)
- [Agent 服务说明](agent/README.md)

## 关键设计

- **SPU + SKU**：商品、颜色、尺码、SKU 四层建模，SKU 是颜色 × 尺码唯一组合。
- **防超卖**：条件 UPDATE + 事务 + 受影响行数判断。
- **订单快照**：订单明细保存商品/分类/颜色/尺码/价格快照，历史订单不受商品变更影响。
- **订单状态机**：所有流转使用条件 UPDATE，防止重复支付/取消。
- **JWT + 拦截器**：不引入完整 Spring Security，仅使用 BCrypt 加密模块。
- **统计口径**：销售额只统计已支付、已发货、已完成订单。
- **导购 Agent**：独立 FastAPI 进程，用 LangGraph 编排模型与只读工具，只调用 Java 现有 GET 接口，不直接读写业务表；身份由 Java `/api/auth/me` 校验并透传用户 token，权限仍由 Java 判断；回答通过 SSE 流式返回，商品/订单卡片和链接由服务端根据真实查询结果生成；选码、洗护、搭配等指南由本地向量索引按需检索，并在回答后列出本轮实际提供的片段，不把指南当店铺规则或商品事实。
- **Agent 边界**：仅商城买家使用，需要登录；只查商品和当前用户自己的订单，不提供加购、下单、支付、取消等写操作；单进程运行，并发锁和限流保存在进程内。

## 构建与测试

```bash
cd demo
mvnw.cmd clean package

cd ../frontend
npm run build

cd ../agent
pip install -r requirements-dev.txt
pytest
```

Java 侧测试分两层，默认 `mvn test`（或 `mvnw.cmd test`）只跑不需要数据库的那一层，clone 后即可通过：

| 层 | 命令 | 依赖 | 用例 |
|---|---|---|---|
| 错误契约：`MockMvcBuilders.standaloneSetup` + Mockito，绕开拦截器与 MyBatis | `mvnw.cmd test` | 无 | 13 个，覆盖 `GlobalExceptionHandler` 全部分支与 Bean Validation 文案 |
| 真库：下单/支付/取消的状态条件、订单快照、库存防超卖并发 | `mvnw.cmd test -Dtest='OrderFlowIntegrationTest,StockOvertestConcurrencyIT' -Dsurefire.excludedGroups=` | 本机 MySQL `clothing_mall` | 6 个，标了 `@Tag("integration")`，由 `pom.xml` 的 surefire `excludedGroups` 从默认构建里排除 |

真库用例只操作 `conc` / `l2` 前缀自建的分类、商品、SKU、账号与订单，`MallFixture.purge` 在用例前后各清一次，跑完 10 张表行数回到执行前。

覆盖率已接 JaCoCo（`pom.xml` 里 prepare-agent + test 阶段出报表，报告在 `demo/target/site/jacoco/`）。本机工程目录含中文时默认 `target/jacoco.exec` 不落盘，需要显式指到 ASCII 路径：

```bash
mvn test -Djacoco.destFile=C:\tmp\jacoco.exec -Djacoco.dataFile=C:\tmp\jacoco.exec
```

只跑默认那层是 2.9% 指令覆盖（13 条契约用例只穿过异常 advice 与校验），连真库层一起跑是 18.0%（1444/8032 指令），其中 `OrderServiceImpl` 48.3%、`common.exception` 79.9%，controller 与 interceptor 仍接近 0。这些数字说明的是测试面有多大，不代表质量高低。

Agent 侧覆盖率接的是 pytest-cov：`pytest -q -m "not integration" --cov=app` 得 83%，口径见 [agent/README.md](agent/README.md)。

Agent 测试使用 SQLite、假 Java 客户端和脚本化模型，不依赖真实模型 key 或已启动的 Java 服务，覆盖工具筛选与脱敏、工具循环与轮数上限、SSE 事件、会话隔离、并发锁、限流和错误降级。

后端接口与浏览器 UI 流程用例见 [test-cases.md](demo/docs/test-cases.md)。

## Git 规范

提交信息采用 Conventional Commits，例如：

```
feat(order): deduct stock atomically on order creation
fix(auth): reject disabled users during login
docs: add ER diagram and API reference
```

提交前展示变更摘要；不自动 push。

## 说明

GitHub 上的同类模板仅用于参考表结构和业务流程，本项目代码为独立重写，不包含 GPL 代码。

当前范围为课程设计：Java 后端保持单体，单机 MySQL，无 Redis/消息队列；导购 Agent 是独立的 FastAPI 进程，只读查询、单进程运行。支付为模拟支付；未包含真实退款、优惠券、评价和收藏，Agent 不代替用户执行加购、下单或取消操作。
