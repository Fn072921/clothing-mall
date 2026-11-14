# 数据库 ER 图

数据库：`clothing_mall`，MySQL 8，字符集 `utf8mb4`。

```mermaid
erDiagram
    sys_user {
        bigint id PK
        varchar username UK "登录名"
        varchar password "BCrypt 密文"
        varchar nickname
        varchar phone
        varchar email
        varchar avatar
        tinyint gender "0未知 1男 2女"
        varchar role "USER / ADMIN"
        tinyint status "1正常 0禁用"
        datetime create_time
        datetime update_time
        tinyint is_deleted
    }

    category {
        bigint id PK
        varchar name
        bigint parent_id "0 为一级分类"
        int sort
        tinyint status
        datetime create_time
        datetime update_time
        tinyint is_deleted
    }

    product {
        bigint id PK
        bigint category_id FK
        varchar name
        varchar subtitle
        varchar main_image
        longtext detail
        decimal min_price
        decimal max_price
        int sales
        int review_count
        decimal avg_rating
        tinyint status "1上架 0下架"
        int sort
        datetime create_time
        datetime update_time
        tinyint is_deleted
    }

    product_color {
        bigint id PK
        bigint product_id FK
        varchar name
        varchar image
        int sort
        datetime create_time
    }

    product_size {
        bigint id PK
        bigint product_id FK
        varchar name
        int sort
        datetime create_time
    }

    product_sku {
        bigint id PK
        bigint product_id FK
        bigint color_id FK
        bigint size_id FK
        varchar sku_code UK
        decimal price
        int stock
        int sales
        tinyint status
        datetime create_time
        datetime update_time
    }

    cart_item {
        bigint id PK
        bigint user_id FK
        bigint sku_id FK
        int quantity
        tinyint checked
        datetime create_time
        datetime update_time
    }

    address {
        bigint id PK
        bigint user_id FK
        varchar receiver
        varchar phone
        varchar province
        varchar city
        varchar district
        varchar detail
        tinyint is_default
        datetime create_time
        datetime update_time
    }

    orders {
        bigint id PK
        varchar order_no UK
        bigint user_id FK
        decimal total_amount
        decimal freight_amount
        decimal pay_amount
        tinyint status "0待付款 1待发货 2待收货 3已完成 4已取消"
        tinyint pay_type "1支付宝 2微信"
        varchar receiver
        varchar phone
        varchar address_snapshot
        varchar remark
        varchar logistics_company
        varchar logistics_no
        datetime pay_time
        datetime ship_time
        datetime finish_time
        datetime cancel_time
        datetime create_time
        datetime update_time
    }

    order_item {
        bigint id PK
        bigint order_id FK
        varchar order_no
        bigint product_id FK
        bigint sku_id FK
        varchar product_name "下单快照"
        varchar product_image "下单快照"
        bigint category_id "下单快照"
        varchar category_name "下单快照"
        varchar color_name "下单快照"
        varchar size_name "下单快照"
        varchar sku_code
        decimal price "下单快照"
        int quantity
        decimal subtotal
        tinyint is_reviewed
        datetime create_time
    }

    category ||--o{ category : "parent_id"
    category ||--o{ product : "category_id"
    product ||--o{ product_color : "product_id"
    product ||--o{ product_size : "product_id"
    product ||--o{ product_sku : "product_id"
    product_color ||--o{ product_sku : "color_id"
    product_size ||--o{ product_sku : "size_id"
    sys_user ||--o{ cart_item : "user_id"
    product_sku ||--o{ cart_item : "sku_id"
    sys_user ||--o{ address : "user_id"
    sys_user ||--o{ orders : "user_id"
    orders ||--|{ order_item : "order_id"
    product ||--o{ order_item : "product_id"
    product_sku ||--o{ order_item : "sku_id"
    category ||--o{ order_item : "category_id"
```

## 关键设计说明

### SPU / SKU

- `product` 是商品 SPU，只描述商品级信息（名称、分类、主图、详情、价格区间）。
- `product_color` 和 `product_size` 是商品级规格。
- `product_sku` 是颜色 × 尺码的唯一组合，独立维护价格和库存。
- 唯一索引 `uk_product_color_size (product_id, color_id, size_id)` 防止重复组合；`uk_sku_code` 防止编码重复。
- 例：T恤 × 黑色/白色 × S/M/L = 6 个 SKU。

### 订单快照

`order_item` 保存商品名称、图片、分类、颜色、尺码、SKU 编码和下单价格。商品后续改价、改分类或下架时，历史订单展示不会变化。

### 状态机

```
0 待付款 --支付--> 1 待发货 --发货--> 2 待收货 --确认收货--> 3 已完成
   |                  |
   +----用户取消------> 4 已取消 <----后台取消/退款----+
```

- 用户只能取消 `status=0`。
- 管理员可以取消 `status=0/1`；取消后回补库存。
- 状态流转全部使用条件 UPDATE，避免重复支付、重复取消。

### 库存扣减

```sql
UPDATE product_sku
SET stock = stock - #{quantity}, sales = sales + #{quantity}
WHERE id = #{skuId} AND stock >= #{quantity} AND status = 1;
```

下单事务内按 SKU ID 排序逐条扣减，受影响行数不为 1 时抛出 `4001 库存不足` 并回滚整个订单。

### 索引

- `orders (user_id, status)`、`orders (status, create_time)` 支持用户订单和后台统计。
- `order_item (order_id)`、`order_item (product_id)`、`order_item (category_id)` 支持订单详情和销售统计。
- `category (parent_id)` 支持两级分类树。
- `product (category_id, status)`、`product (status, sort)` 支持商城列表筛选。

### 外键说明

课程设计为简化部署，**没有建立物理外键**，通过字段命名、索引和业务校验维护逻辑关系。生产环境可按上图中的关系补充外键或使用应用层约束。

## 建表脚本

- `demo/sql/01_schema.sql`：10 张核心表。
- `demo/sql/02_data.sql`：分类、商品、颜色、尺码、36 个 SKU 的演示数据。
- 演示订单由后端 `DemoOrderInitializer` 在首次启动时自动生成 18 条，用于统计展示。
