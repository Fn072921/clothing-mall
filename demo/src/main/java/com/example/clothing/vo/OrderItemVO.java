package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class OrderItemVO {

    private Long productId;
    private Long skuId;
    private String productName;
    private String productImage;
    private String colorName;
    private String sizeName;
    private String skuCode;
    private BigDecimal price;
    private Integer quantity;
    private BigDecimal subtotal;
}
