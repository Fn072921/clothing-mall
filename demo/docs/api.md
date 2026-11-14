# REST API 文档

- 基础路径：`http://localhost:8080/api`
- 请求/响应编码：`UTF-8`
- 认证方式：`Authorization: Bearer <token>`
- 日期参数：`yyyy-MM-dd`；时间响应：`yyyy-MM-dd HH:mm:ss`

## 1. 统一响应

```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

| code | 含义 |
|---|---|
| 200 | 成功 |
| 400 | 参数错误 |
| 401 | 未登录或 token 失效 |
| 403 | 无权限 |
| 404 | 资源不存在 |
| 4000 | 通用业务错误 |
| 4001 | 库存不足 |
| 4002 | 订单状态不允许该操作 |
| 500 | 系统异常 |

分页响应：

```json
{
  "list": [],
  "total": 6,
  "pageNum": 1,
  "pageSize": 10
}
```

## 2. 认证

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/auth/register` | 公开 | 商城注册 |
| POST | `/auth/login` | 公开 | 商城登录 |
| POST | `/admin/auth/login` | 公开 | 管理员登录 |
| GET | `/auth/me` | 登录 | 当前用户 |
| PUT | `/auth/profile` | 登录 | 修改昵称/手机/邮箱/头像/性别 |
| PUT | `/auth/password` | 登录 | 修改密码 |

登录请求：

```json
{ "username": "user", "password": "user123" }
```

登录响应：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "token": "eyJhbGciOiJIUzM4NCJ9...",
    "user": {
      "id": 2,
      "username": "user",
      "nickname": "小衣",
      "role": "USER",
      "status": 1
    }
  }
}
```

## 3. 商城分类与商品

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/categories/tree` | 公开 | 启用分类树（两级） |
| GET | `/products` | 公开 | 商品分页 |
| GET | `/products/{id}` | 公开 | 商品详情 + 颜色/尺码/SKU |

`GET /products` 查询参数：

| 参数 | 类型 | 说明 |
|---|---|---|
| pageNum | int | 默认 1 |
| pageSize | int | 默认 12，最大 100 |
| keyword | string | 商品名称/副标题模糊搜索 |
| categoryId | long | 一级分类会包含其二级分类 |
| sortBy | string | `default` / `sales` / `priceAsc` / `priceDesc` / `newest` |

商品详情返回包含：

```json
{
  "id": 1,
  "name": "纯棉圆领T恤",
  "categoryName": "T恤",
  "minPrice": 59.00,
  "maxPrice": 69.00,
  "colors": [{ "id": 1, "name": "黑色", "image": "/images/seed/p1.svg" }],
  "sizes": [{ "id": 1, "name": "S" }],
  "skus": [{ "id": 1, "colorId": 1, "sizeId": 1, "skuCode": "TS-BLK-S", "price": 59.00, "stock": 50, "status": 1 }]
}
```

## 4. 购物车

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/cart` | 登录 | 购物车列表（含失效标记） |
| POST | `/cart` | 登录 | 加入购物车，同 SKU 合并 |
| PUT | `/cart/{id}` | 登录 | 修改数量或勾选状态 |
| PUT | `/cart/checked` | 登录 | 批量勾选 |
| DELETE | `/cart/{id}` | 登录 | 删除一项 |
| DELETE | `/cart?ids=1,2` | 登录 | 批量删除 |

加入购物车：

```json
{ "skuId": 1, "quantity": 2 }
```

修改数量/勾选：

```json
{ "quantity": 3, "checked": 1 }
```

批量勾选：

```json
{ "ids": [1, 2], "checked": 1 }
```

购物车项包含 `invalid` 和 `invalidReason`：商品下架、SKU 停用或库存不足时标记失效，不参与结算。

## 5. 收货地址

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| GET | `/addresses` | 登录 | 地址列表，默认地址在前 |
| POST | `/addresses` | 登录 | 新增地址，首个地址自动默认 |
| PUT | `/addresses/{id}` | 登录 | 修改地址 |
| DELETE | `/addresses/{id}` | 登录 | 删除地址 |
| PUT | `/addresses/{id}/default` | 登录 | 设为默认地址 |

请求示例：

```json
{
  "receiver": "张三",
  "phone": "13800138000",
  "province": "浙江省",
  "city": "杭州市",
  "district": "西湖区",
  "detail": "文三路 1 号",
  "isDefault": 1
}
```

## 6. 商城订单

| 方法 | 路径 | 权限 | 说明 |
|---|---|---|---|
| POST | `/orders/preview` | 登录 | 订单预览（不写库） |
| POST | `/orders` | 登录 | 创建订单 |
| GET | `/orders` | 登录 | 我的订单分页 |
| GET | `/orders/{orderNo}` | 登录 | 订单详情 |
| POST | `/orders/{orderNo}/pay` | 登录 | 模拟支付 |
| PUT | `/orders/{orderNo}/cancel` | 登录 | 取消未付款订单 |
| PUT | `/orders/{orderNo}/confirm` | 登录 | 确认收货 |

预览请求（购物车结算）：

```json
{ "fromCart": true, "items": [] }
```

立即购买：

```json
{ "fromCart": false, "items": [{ "skuId": 1, "quantity": 1 }] }
```

创建订单：

```json
{
  "addressId": 1,
  "fromCart": true,
  "items": [],
  "remark": "请尽快发货"
}
```

支付：

```json
{ "payType": 1 }
```

订单状态：`0 待付款`、`1 待发货`、`2 待收货`、`3 已完成`、`4 已取消`。

## 7. 后台商品与分类

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/products` | 后台商品分页（keyword/categoryId/status） |
| GET | `/admin/products/{id}` | 商品详情（含颜色/尺码/SKU） |
| POST | `/admin/products` | 新建商品 + SKU 矩阵 |
| PUT | `/admin/products/{id}` | 修改商品基本信息 |
| PUT | `/admin/products/{id}/status` | 上架/下架 |
| DELETE | `/admin/products/{id}` | 逻辑删除商品 |
| POST | `/admin/products/{id}/colors` | 新增颜色 |
| DELETE | `/admin/products/{productId}/colors/{colorId}` | 删除颜色（无 SKU 引用） |
| POST | `/admin/products/{id}/sizes` | 新增尺码 |
| DELETE | `/admin/products/{productId}/sizes/{sizeId}` | 删除尺码（无 SKU 引用） |
| PUT | `/admin/products/{id}/skus/batch` | 批量保存 SKU |
| PUT | `/admin/skus/{id}/stock` | 快速修改 SKU 库存 |
| GET | `/admin/categories/tree` | 全部分类树（含停用） |
| POST | `/admin/categories` | 新增分类 |
| PUT | `/admin/categories/{id}` | 修改分类 |
| DELETE | `/admin/categories/{id}` | 删除分类（无子分类/商品） |

新建商品请求：

```json
{
  "categoryId": 4,
  "name": "纯棉圆领T恤",
  "subtitle": "100% 精梳棉，柔软透气",
  "mainImage": "/uploads/2026/11/xxx.jpg",
  "detail": "<p>商品详情</p>",
  "status": 1,
  "sort": 10,
  "colors": [{ "name": "黑色", "sort": 1 }, { "name": "白色", "sort": 2 }],
  "sizes": [{ "name": "S", "sort": 1 }, { "name": "M", "sort": 2 }],
  "skus": [
    { "colorName": "黑色", "sizeName": "S", "skuCode": "TS-BLK-S", "price": 59, "stock": 50, "status": 1 }
  ]
}
```

SKU 批量保存：

```json
{
  "skus": [
    { "id": 1, "colorId": 1, "sizeId": 1, "skuCode": "TS-BLK-S", "price": 59, "stock": 50, "status": 1 }
  ]
}
```

## 8. 后台订单

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/orders` | 订单分页：orderNo/status/receiverPhone/startDate/endDate |
| GET | `/admin/orders/{orderNo}` | 订单详情 |
| PUT | `/admin/orders/{orderNo}/ship` | 发货（1→2） |
| PUT | `/admin/orders/{orderNo}/cancel` | 取消（0/1→4，回补库存） |

发货请求：

```json
{ "logisticsCompany": "顺丰速运", "logisticsNo": "SF123456789" }
```

## 9. 后台用户

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/users` | 用户分页：keyword/role/status |
| PUT | `/admin/users/{id}/status` | 启用/禁用（0/1） |
| PUT | `/admin/users/{id}/reset-password` | 重置密码为 123456 |

- 不能禁用当前登录管理员。
- 至少保留一个启用的管理员。

## 10. 销售统计

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/admin/stats/overview` | 今日销售额/订单/待发货/会员数/累计销售额 |
| GET | `/admin/stats/sales-trend` | 销售趋势，`granularity=day/month` |
| GET | `/admin/stats/category-sales` | 品类销售额 |
| GET | `/admin/stats/top-products` | 热销商品 Top N |
| GET | `/admin/stats/order-status` | 订单状态分布 |

通用可选参数：`startDate=2026-10-16&endDate=2026-11-14`；缺省为最近 30 天。`top-products` 额外支持 `limit`（默认 5，最大 20）。

统计口径：`orders.status IN (1,2,3)`。

## 11. 图片上传

`POST /api/admin/upload/image`，`multipart/form-data`，字段名 `file`。

- 仅管理员。
- 支持 jpg/jpeg/png/webp/gif。
- 最大 5MB。
- 返回：

```json
{ "url": "/uploads/2026/11/xxxx.jpg", "name": "xxxx.jpg" }
```
