# 服装销售系统

基于 Spring Boot + Vue 3 的服装销售系统，包含后台管理与前台商城，支持服装颜色/尺码多规格 SKU 和库存管理。项目用于 Java 高级框架技术课程设计。

## 技术栈

- 后端：Java 21、Spring Boot 3.5.16、MyBatis-Plus 3.5.18.1、MySQL 8、JWT、BCrypt
- 前端：Vue 3、Vite、Element Plus、Pinia、Vue Router、Axios、ECharts
- 项目结构：前后端分离，`demo/` 为后端，`frontend/` 为前端，两个目录平级

## 目录结构

```
课设/
├── demo/       # Spring Boot 后端
│   ├── sql/    # 建库、建表、演示数据
│   └── src/
├── frontend/   # Vue 3 前端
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

### 4. 启动前端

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

## 功能模块

- 后台：商品管理、分类管理、颜色/尺码/SKU 管理、库存管理、订单管理、用户管理、销售统计
- 商城：注册登录、商品浏览搜索、商品详情、购物车、收货地址、下单、模拟支付、我的订单
- 服装特色：SPU + 颜色 + 尺码 + SKU 多规格库存，订单保存商品/规格/价格快照

## Git 规范

提交信息采用 Conventional Commits，例如：

```
feat(order): deduct stock atomically on order creation
fix(auth): reject disabled users during login
docs: add ER diagram and API reference
```

详细的提交规范见 `demo/docs` 或项目计划文档。

## 说明

GitHub 上的同类模板仅用于参考表结构和业务流程，本项目代码为独立重写，不包含 GPL 代码。
