-- Clothing sales system schema
-- MySQL 8.0+, utf8mb4
CREATE DATABASE IF NOT EXISTS clothing_mall
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE clothing_mall;

SET NAMES utf8mb4;

-- ------------------------------------------------------------
-- Users and administrators share this table; role separates them.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sys_user (
    id          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
    username    VARCHAR(50) NOT NULL COMMENT '登录名',
    password    VARCHAR(100) NOT NULL COMMENT 'BCrypt 密码',
    nickname    VARCHAR(50)  DEFAULT NULL COMMENT '昵称',
    phone       VARCHAR(20)  DEFAULT NULL COMMENT '手机号',
    email       VARCHAR(100) DEFAULT NULL COMMENT '邮箱',
    avatar      VARCHAR(255) DEFAULT NULL COMMENT '头像',
    gender      TINYINT      NOT NULL DEFAULT 0 COMMENT '0 未知 1 男 2 女',
    role        VARCHAR(20)  NOT NULL DEFAULT 'USER' COMMENT 'USER / ADMIN',
    status      TINYINT      NOT NULL DEFAULT 1 COMMENT '1 正常 0 禁用',
    create_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_deleted  TINYINT      NOT NULL DEFAULT 0 COMMENT '0 未删除 1 已删除',
    PRIMARY KEY (id),
    UNIQUE KEY uk_username (username),
    KEY idx_role_status (role, status)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '用户';

-- ------------------------------------------------------------
-- Two-level categories: parent_id = 0 means top level.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS category (
    id          BIGINT      NOT NULL AUTO_INCREMENT,
    name        VARCHAR(50) NOT NULL COMMENT '分类名称',
    parent_id   BIGINT      NOT NULL DEFAULT 0 COMMENT '父分类 ID，0 为一级分类',
    sort        INT         NOT NULL DEFAULT 0 COMMENT '排序',
    status      TINYINT     NOT NULL DEFAULT 1 COMMENT '1 启用 0 停用',
    create_time DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_deleted  TINYINT     NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    KEY idx_parent (parent_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '商品分类';

-- ------------------------------------------------------------
-- Product SPU
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS product (
    id           BIGINT       NOT NULL AUTO_INCREMENT,
    category_id  BIGINT       NOT NULL COMMENT '分类 ID',
    name         VARCHAR(100) NOT NULL COMMENT '商品名称',
    subtitle     VARCHAR(200)  DEFAULT NULL COMMENT '副标题',
    main_image   VARCHAR(255)  DEFAULT NULL COMMENT '主图',
    detail       LONGTEXT      DEFAULT NULL COMMENT '详情 HTML',
    min_price    DECIMAL(10, 2) NOT NULL DEFAULT 0.00 COMMENT '最低价',
    max_price    DECIMAL(10, 2) NOT NULL DEFAULT 0.00 COMMENT '最高价',
    sales        INT          NOT NULL DEFAULT 0 COMMENT '销量',
    review_count INT          NOT NULL DEFAULT 0 COMMENT '评价数',
    avg_rating   DECIMAL(3, 2) NOT NULL DEFAULT 5.00 COMMENT '平均评分',
    status       TINYINT      NOT NULL DEFAULT 1 COMMENT '1 上架 0 下架',
    sort         INT          NOT NULL DEFAULT 0 COMMENT '排序',
    create_time  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_deleted   TINYINT      NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    KEY idx_category_status (category_id, status),
    KEY idx_status_sort (status, sort)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '商品 SPU';

-- ------------------------------------------------------------
-- Product colors (per product)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS product_color (
    id          BIGINT      NOT NULL AUTO_INCREMENT,
    product_id  BIGINT      NOT NULL,
    name        VARCHAR(30) NOT NULL COMMENT '颜色名称',
    image       VARCHAR(255) DEFAULT NULL COMMENT '颜色图片',
    sort        INT         NOT NULL DEFAULT 0,
    create_time DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_product (product_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '商品颜色';

-- ------------------------------------------------------------
-- Product sizes (per product)
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS product_size (
    id          BIGINT      NOT NULL AUTO_INCREMENT,
    product_id  BIGINT      NOT NULL,
    name        VARCHAR(30) NOT NULL COMMENT '尺码名称',
    sort        INT         NOT NULL DEFAULT 0,
    create_time DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_product (product_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '商品尺码';

-- ------------------------------------------------------------
-- SKU: one row per color + size combination, with its own stock.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS product_sku (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    product_id  BIGINT       NOT NULL,
    color_id    BIGINT       NOT NULL,
    size_id     BIGINT       NOT NULL,
    sku_code    VARCHAR(64)  NOT NULL COMMENT 'SKU 编码',
    price       DECIMAL(10, 2) NOT NULL COMMENT 'SKU 售价',
    stock       INT          NOT NULL DEFAULT 0 COMMENT '库存',
    sales       INT          NOT NULL DEFAULT 0 COMMENT '销量',
    status      TINYINT      NOT NULL DEFAULT 1 COMMENT '1 启用 0 停用',
    create_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_sku_code (sku_code),
    UNIQUE KEY uk_product_color_size (product_id, color_id, size_id),
    KEY idx_product (product_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '商品 SKU';

-- ------------------------------------------------------------
-- Shopping cart
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cart_item (
    id          BIGINT  NOT NULL AUTO_INCREMENT,
    user_id     BIGINT  NOT NULL,
    sku_id      BIGINT  NOT NULL,
    quantity    INT     NOT NULL DEFAULT 1,
    checked     TINYINT NOT NULL DEFAULT 1 COMMENT '1 选中 0 未选中',
    create_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_user_sku (user_id, sku_id),
    KEY idx_user (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '购物车';

-- ------------------------------------------------------------
-- Shipping address
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS address (
    id          BIGINT       NOT NULL AUTO_INCREMENT,
    user_id     BIGINT       NOT NULL,
    receiver    VARCHAR(50)  NOT NULL COMMENT '收货人',
    phone       VARCHAR(20)  NOT NULL COMMENT '手机号',
    province    VARCHAR(50)  DEFAULT NULL,
    city        VARCHAR(50)  DEFAULT NULL,
    district    VARCHAR(50)  DEFAULT NULL,
    detail      VARCHAR(200) NOT NULL COMMENT '详细地址',
    is_default  TINYINT      NOT NULL DEFAULT 0 COMMENT '1 默认地址',
    create_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_user (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '收货地址';

-- ------------------------------------------------------------
-- Orders
-- status: 0 待付款, 1 待发货, 2 待收货, 3 已完成, 4 已取消
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS orders (
    id                BIGINT       NOT NULL AUTO_INCREMENT,
    order_no          VARCHAR(32)  NOT NULL COMMENT '订单号',
    user_id           BIGINT       NOT NULL,
    total_amount      DECIMAL(10, 2) NOT NULL DEFAULT 0.00 COMMENT '商品总额',
    freight_amount    DECIMAL(10, 2) NOT NULL DEFAULT 0.00 COMMENT '运费',
    pay_amount        DECIMAL(10, 2) NOT NULL DEFAULT 0.00 COMMENT '应付金额',
    status            TINYINT      NOT NULL DEFAULT 0 COMMENT '0 待付款 1 待发货 2 待收货 3 已完成 4 已取消',
    pay_type          TINYINT      DEFAULT NULL COMMENT '1 支付宝 2 微信',
    receiver          VARCHAR(50)  DEFAULT NULL,
    phone             VARCHAR(20)  DEFAULT NULL,
    address_snapshot  VARCHAR(500) DEFAULT NULL COMMENT '收货地址快照',
    remark            VARCHAR(255) DEFAULT NULL,
    logistics_company VARCHAR(50)  DEFAULT NULL,
    logistics_no      VARCHAR(50)  DEFAULT NULL,
    pay_time          DATETIME     DEFAULT NULL,
    ship_time         DATETIME     DEFAULT NULL,
    finish_time       DATETIME     DEFAULT NULL,
    cancel_time       DATETIME     DEFAULT NULL,
    create_time       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_order_no (order_no),
    KEY idx_user_status (user_id, status),
    KEY idx_status_create (status, create_time)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '订单';

-- ------------------------------------------------------------
-- Order items keep snapshots so history survives product edits.
-- ------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_item (
    id            BIGINT       NOT NULL AUTO_INCREMENT,
    order_id      BIGINT       NOT NULL,
    order_no      VARCHAR(32)  NOT NULL,
    product_id    BIGINT       NOT NULL,
    sku_id        BIGINT       NOT NULL,
    product_name  VARCHAR(100) NOT NULL,
    product_image VARCHAR(255) DEFAULT NULL,
    category_id   BIGINT       DEFAULT NULL,
    category_name VARCHAR(50)  DEFAULT NULL,
    color_name    VARCHAR(30)  DEFAULT NULL,
    size_name     VARCHAR(30)  DEFAULT NULL,
    sku_code      VARCHAR(64)  DEFAULT NULL,
    price         DECIMAL(10, 2) NOT NULL,
    quantity      INT          NOT NULL,
    subtotal      DECIMAL(10, 2) NOT NULL,
    is_reviewed   TINYINT      NOT NULL DEFAULT 0,
    create_time   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_order (order_id),
    KEY idx_product (product_id),
    KEY idx_category (category_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '订单明细';
