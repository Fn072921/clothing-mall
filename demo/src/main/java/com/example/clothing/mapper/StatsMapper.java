package com.example.clothing.mapper;

import com.example.clothing.vo.CategorySalesVO;
import com.example.clothing.vo.OrderStatusVO;
import com.example.clothing.vo.SalesTrendVO;
import com.example.clothing.vo.TopProductVO;
import org.apache.ibatis.annotations.Param;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

public interface StatsMapper {

    BigDecimal todaySales();

    Long todayOrderCount();

    Long pendingShipmentCount();

    Long userCount();

    BigDecimal totalSales();

    List<SalesTrendVO> salesTrend(@Param("start") LocalDateTime start,
                                  @Param("end") LocalDateTime end,
                                  @Param("granularity") String granularity);

    List<CategorySalesVO> categorySales(@Param("start") LocalDateTime start,
                                        @Param("end") LocalDateTime end);

    List<TopProductVO> topProducts(@Param("start") LocalDateTime start,
                                   @Param("end") LocalDateTime end,
                                   @Param("limit") Integer limit);

    List<OrderStatusVO> orderStatus(@Param("start") LocalDateTime start,
                                    @Param("end") LocalDateTime end);
}
