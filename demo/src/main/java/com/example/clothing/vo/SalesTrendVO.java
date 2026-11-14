package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class SalesTrendVO {

    private String statDate;
    private Long orderCount;
    private BigDecimal salesAmount;
}
