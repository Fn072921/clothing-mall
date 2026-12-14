# 衣序 · 服装销售系统

基于 Spring Boot + Vue 3 的前后端分离服装销售系统，包含后台管理与前台商城，支持服装颜色/尺码多规格 SKU、库存扣减、订单状态机、模拟支付与销售统计。项目用于 Java 高级框架技术课程设计。

## 技术栈

- 后端：Java 21、Spring Boot 3.5.16、MyBatis-Plus 3.5.18.1、MySQL 8、JWT、BCrypt
- 前端：Vue 3、Vite、Element Plus、Pinia、Vue Router、Axios、ECharts
- 结构：`demo/` 后端，`frontend/` 前端，两个目录平级；`demo/docs/` 课程文档

## 功能模块

- 认证：商城用户注册/登录、管理员登录、JWT 鉴权、个人资料与密码修改
- 商品：两级分类、商品 SPU、颜色/尺码、SKU 矩阵、上下架、图片上传
- 商城：首页、搜索/分类筛选、商品详情、SKU 价格库存联动
- 购物车：同 SKU 合并、数量修改、勾选、失效商品标记
- 地址：收货地址 CRUD、默认地址
- 订单：预览、下单、库存条件扣减、订单快照、模拟支付、取消、确认收货
- 后台：商品/分类/订单/用户管理、发货、取消、重置密码、销售统计
- 统计：今日概览、按日/月销售趋势、品类销售额、热销商品 Top、订单状态分布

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

### 6. 启动导购 Agent（可选）

商城登录后右下角的「搭配顾问」由独立的 Python FastAPI 服务提供，只读查询商品和自己的订单，使用 OpenAI 兼容的模型接口。

```bash
cd agent
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # 填入 LLM_API_KEY 等配置
python -m uvicorn app.main:app --port 8001
```

需要先启动 MySQL 和 Spring Boot。Agent 首次启动会在同一库中自动创建 `agent_conversation`、`agent_message` 两张表，不修改业务表；未配置模型密钥时其他页面不受影响，只有助手返回不可用。详细配置、接口和限制见 [agent/README.md](agent/README.md)。

## 主要页面

- 商城：首页、全部商品、商品详情、购物车、结算、支付、我的订单、订单详情、收货地址
- 后台：仪表盘、商品管理、分类管理、订单管理、用户管理、销售统计

## 文档

- [架构与实现说明](demo/docs/architecture.md)
- [数据库 ER 图](demo/docs/er-diagram.md)
- [REST API 文档](demo/docs/api.md)
- [测试用例与验证记录](demo/docs/test-cases.md)
- [答辩演示脚本](demo/docs/demo-script.md)

## 关键设计

- **SPU + SKU**：商品、颜色、尺码、SKU 四层建模，SKU 是颜色 × 尺码唯一组合。
- **防超卖**：条件 UPDATE + 事务 + 受影响行数判断；并发测试已验证。
- **订单快照**：订单明细保存商品/分类/颜色/尺码/价格快照，历史订单不受商品变更影响。
- **订单状态机**：所有流转使用条件 UPDATE，防止重复支付/取消。
- **JWT + 拦截器**：不引入完整 Spring Security，仅使用 BCrypt 加密模块。
- **统计口径**：销售额只统计已支付、已发货、已完成订单。

## 构建与测试

```bash
cd demo
mvnw.cmd clean package -DskipTests

cd ../frontend
npm run build
```

后端接口、浏览器 UI 流程与并发下单测试记录见 [test-cases.md](demo/docs/test-cases.md)。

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

当前范围为课程设计：单机 MySQL，无 Redis/消息队列/微服务；支付为模拟支付；未包含真实退款、优惠券、评价和收藏。
