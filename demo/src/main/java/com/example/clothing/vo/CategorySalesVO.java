package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class CategorySalesVO {

    private Long categoryId;
    private String categoryName;
    private Long salesQuantity;
    private BigDecimal salesAmount;
}
