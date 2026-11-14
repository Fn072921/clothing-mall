package com.example.clothing.service;

import com.example.clothing.vo.CategorySalesVO;
import com.example.clothing.vo.OrderStatusVO;
import com.example.clothing.vo.SalesTrendVO;
import com.example.clothing.vo.StatsOverviewVO;
import com.example.clothing.vo.TopProductVO;

import java.time.LocalDate;
import java.util.List;

public interface StatsService {

    StatsOverviewVO overview();

    List<SalesTrendVO> salesTrend(String granularity, LocalDate startDate, LocalDate endDate);

    List<CategorySalesVO> categorySales(LocalDate startDate, LocalDate endDate);

    List<TopProductVO> topProducts(LocalDate startDate, LocalDate endDate, Integer limit);

    List<OrderStatusVO> orderStatus(LocalDate startDate, LocalDate endDate);
}
