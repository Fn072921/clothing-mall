package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;

@Data
public class StatsOverviewVO {

    private BigDecimal todaySales;
    private Long todayOrders;
    private Long pendingShipment;
    private Long userCount;
    private BigDecimal totalSales;
}
