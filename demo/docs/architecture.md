# 系统架构与实现说明

## 1. 总体结构

```
课设/
├── demo/       Spring Boot 3.5.16 后端
│   ├── src/main/java/com/example/clothing/
│   ├── src/main/resources/
│   ├── sql/
│   └── docs/
└── frontend/   Vue 3 + Vite 前端
```

前后端分离：后端 8080，前端 5173。开发期由 Vite 代理 `/api` 和 `/uploads` 到后端。

## 2. 后端分层

```
controller → service → mapper → MySQL
     ↑           ↑
    DTO         VO
```

- `controller/auth`：登录、注册、当前用户、资料与密码。
- `controller/mall`：分类、商品、购物车、地址、订单。
- `controller/admin`：后台商品、分类、订单、用户、统计、上传。
- `service/impl`：业务逻辑、事务、权限归属校验。
- `mapper`：MyBatis-Plus BaseMapper + 自定义库存/统计 SQL。
- `entity`：数据库实体。
- `dto`：请求参数与校验注解。
- `vo`：响应视图。
- `common`：统一返回体、异常处理、JWT、订单号、枚举。
- `config`：MyBatis-Plus 分页、WebMvc、JWT 属性、上传属性、初始化器。
- `interceptor`：JWT 登录与角色校验。

## 3. 认证与权限

- 用户和管理员共用 `sys_user`，通过 `role` 区分。
- 登录成功后签发 JWT（HS384，密钥 ≥32 字节，默认 24 小时）。
- `JwtAuthInterceptor` 拦截 `/api/**`：
  - `POST /api/auth/login`、`POST /api/auth/register`、`POST /api/admin/auth/login` 公开。
  - `GET /api/products/**`、`GET /api/categories/**` 公开。
  - 其他接口解析 `Authorization: Bearer <token>`。
  - `/api/admin/**` 要求 `role=ADMIN`。
  - 失败直接写 401/403 JSON，不进入 Controller。
- 密码使用 BCrypt，强度 10。
- `UserContext` 使用 ThreadLocal 保存当前用户，`afterCompletion` 清理。
- 不引入完整 Spring Security，只使用 `spring-security-crypto` 的 BCrypt，降低课程设计复杂度。

## 4. 商品与 SKU

- 商品是 SPU：名称、分类、主图、详情、价格区间、上下架状态。
- 颜色和尺码是商品级规格。
- SKU 是颜色 × 尺码组合，独立价格与库存。
- 后台创建商品时一次性提交 SPU + 颜色 + 尺码 + SKU 矩阵，服务端校验：
  - 颜色/尺码名称不重复。
  - SKU 覆盖全部颜色 × 尺码组合。
  - SKU 编码不重复。
  - 自动计算 `min_price` / `max_price`。
- 商品列表和详情只返回上架商品；后台列表包含上下架状态。
- 图片上传保存到本地 `uploads/yyyy/MM/`，数据库只存相对 URL。

## 5. 购物车与订单

### 购物车

- `cart_item` 对 `(user_id, sku_id)` 唯一，重复加购合并数量。
- 返回购物车 VO 时联表商品、SKU、颜色、尺码，并标记：
  - 商品下架
  - SKU 停用
  - 库存不足
- 失效商品不参与结算。

### 下单

1. 校验地址归属。
2. 解析商品：购物车勾选项或立即购买项。
3. 重新校验商品状态、SKU 状态、库存、价格。
4. 服务端计算商品金额、运费、应付金额（满 99 免运费，否则 10 元）。
5. 插入 `orders`（状态 0）。
6. 按 SKU ID 排序，逐条条件 UPDATE 扣库存。
7. 插入 `order_item` 快照。
8. 清空已下单的购物车项。
9. 事务提交；任一步失败全部回滚。

### 支付与后台订单

- 用户支付：条件更新 `0 → 1`，写入支付方式与支付时间，并增加商品级销量。
- 用户取消：条件更新 `0 → 4`，回补 SKU 库存和销量。
- 管理员发货：条件更新 `1 → 2`，写入物流公司与单号。
- 用户确认收货：条件更新 `2 → 3`。
- 管理员取消：`0/1 → 4`，回补库存；已支付订单同时回退商品级销量。
- 重复操作由状态条件和受影响行数拦截，返回 `4002 订单状态不允许该操作`。

## 6. 销售统计

统计口径：`orders.status IN (1,2,3)`，即已支付、已发货、已完成。

- 概览：今日销售额、今日订单数、待发货数、会员数、累计销售额。
- 趋势：按日或按月聚合，Service 补齐缺失日期并填 0。
- 品类销售：基于 `order_item` 的分类快照聚合。
- 热销商品：按销量 Top N。
- 订单状态分布：按状态聚合，补齐 0-4。
- SQL 位于 `src/main/resources/mapper/StatsMapper.xml`。

## 7. 前端结构

- 一个 Vue 应用，两套布局：
  - `MallLayout`：商城导航、搜索、购物车角标、用户菜单。
  - `AdminLayout`：深绿色侧边栏、后台顶栏。
- 路由守卫：
  - `requiresAuth` 无 token 跳登录。
  - `requiresAdmin` 非管理员跳 403。
- Pinia：
  - `user`：token、用户信息、登录/登出。
  - `cart`：购物车列表、角标、勾选、合计。
- Axios 拦截器统一处理 token、401/403、业务错误。
- ECharts 封装为 `BaseChart`，在卸载时 `dispose`，避免内存泄漏。

## 8. 技术取舍

| 选择 | 原因 |
|---|---|
| JWT + 拦截器，不引完整 Spring Security | 只有 USER/ADMIN 两种角色，配置更可控，答辩易解释 |
| MyBatis-Plus + XML 统计 | 单表 CRUD 高效，复杂统计 SQL 清晰 |
| 一个 Vue 应用 + 两套布局 | 避免维护两个 Node 工程 |
| 本地图片上传 | 不依赖 OSS，课设环境可离线运行 |
| 模拟支付 | 不接真实支付渠道，聚焦订单状态机 |
| 自动演示订单 | 首次启动生成 18 条历史订单，统计图表开箱即有数据 |

## 9. 已知边界

- 单机 MySQL，无 Redis/消息队列/微服务。
- 无真实退款、优惠券、评价、收藏、轮播图。
- JWT 无状态登出，旧 token 到期前仍有效。
- 管理员重置密码后旧 token 不会立即失效。
- 演示订单由 `DemoOrderInitializer` 生成，可通过 `app.demo-data.enabled=false` 关闭。
