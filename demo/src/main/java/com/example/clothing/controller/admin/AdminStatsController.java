package com.example.clothing.controller.admin;

import com.example.clothing.common.result.Result;
import com.example.clothing.service.StatsService;
import com.example.clothing.vo.CategorySalesVO;
import com.example.clothing.vo.OrderStatusVO;
import com.example.clothing.vo.SalesTrendVO;
import com.example.clothing.vo.StatsOverviewVO;
import com.example.clothing.vo.TopProductVO;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;

@RestController
@RequestMapping("/api/admin/stats")
@RequiredArgsConstructor
public class AdminStatsController {

    private final StatsService statsService;

    @GetMapping("/overview")
    public Result<StatsOverviewVO> overview() {
        return Result.success(statsService.overview());
    }

    @GetMapping("/sales-trend")
    public Result<List<SalesTrendVO>> salesTrend(
            @RequestParam(defaultValue = "day") String granularity,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate endDate) {
        return Result.success(statsService.salesTrend(granularity, startDate, endDate));
    }

    @GetMapping("/category-sales")
    public Result<List<CategorySalesVO>> categorySales(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate endDate) {
        return Result.success(statsService.categorySales(startDate, endDate));
    }

    @GetMapping("/top-products")
    public Result<List<TopProductVO>> topProducts(
            @RequestParam(defaultValue = "5") Integer limit,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate endDate) {
        return Result.success(statsService.topProducts(startDate, endDate, limit));
    }

    @GetMapping("/order-status")
    public Result<List<OrderStatusVO>> orderStatus(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate endDate) {
        return Result.success(statsService.orderStatus(startDate, endDate));
    }
}
