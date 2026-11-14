package com.example.clothing.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Data
@TableName("order_item")
public class OrderItem {

    @TableId(type = IdType.AUTO)
    private Long id;

    private Long orderId;
    private String orderNo;
    private Long productId;
    private Long skuId;
    private String productName;
    private String productImage;
    private Long categoryId;
    private String categoryName;
    private String colorName;
    private String sizeName;
    private String skuCode;
    private BigDecimal price;
    private Integer quantity;
    private BigDecimal subtotal;
    private Integer isReviewed;
    private LocalDateTime createTime;
}
