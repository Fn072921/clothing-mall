package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class CartItemVO {

    private Long id;
    private Long skuId;
    private Long productId;
    private String productName;
    private String productImage;
    private String colorName;
    private String sizeName;
    private BigDecimal price;
    private Integer stock;
    private Integer quantity;
    private Integer checked;
    private BigDecimal subtotal;
    private Boolean invalid;
    private String invalidReason;
}
