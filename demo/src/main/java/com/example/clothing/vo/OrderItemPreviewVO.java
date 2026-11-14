package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class OrderItemPreviewVO {

    private Long skuId;
    private Long productId;
    private String productName;
    private String productImage;
    private String colorName;
    private String sizeName;
    private String skuCode;
    private BigDecimal price;
    private Integer quantity;
    private BigDecimal subtotal;
    private Integer stock;
}
