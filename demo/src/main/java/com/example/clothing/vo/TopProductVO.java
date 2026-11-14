package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class TopProductVO {

    private Long productId;
    private String productName;
    private Long salesQuantity;
    private BigDecimal salesAmount;
}
