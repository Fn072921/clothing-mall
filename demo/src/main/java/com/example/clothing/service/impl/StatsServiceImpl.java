package com.example.clothing.service.impl;

import com.example.clothing.mapper.StatsMapper;
import com.example.clothing.service.StatsService;
import com.example.clothing.vo.CategorySalesVO;
import com.example.clothing.vo.OrderStatusVO;
import com.example.clothing.vo.SalesTrendVO;
import com.example.clothing.vo.StatsOverviewVO;
import com.example.clothing.vo.TopProductVO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class StatsServiceImpl implements StatsService {

    private static final DateTimeFormatter MONTH_FORMATTER = DateTimeFormatter.ofPattern("yyyy-MM");

    private final StatsMapper statsMapper;

    @Override
    public StatsOverviewVO overview() {
        StatsOverviewVO vo = new StatsOverviewVO();
        vo.setTodaySales(nullToZero(statsMapper.todaySales()));
        vo.setTodayOrders(nullToZero(statsMapper.todayOrderCount()));
        vo.setPendingShipment(nullToZero(statsMapper.pendingShipmentCount()));
        vo.setUserCount(nullToZero(statsMapper.userCount()));
        vo.setTotalSales(nullToZero(statsMapper.totalSales()));
        return vo;
    }

    @Override
    public List<SalesTrendVO> salesTrend(String granularity, LocalDate startDate, LocalDate endDate) {
        LocalDate[] range = resolveRange(startDate, endDate);
        String normalized = "month".equalsIgnoreCase(granularity) ? "month" : "day";
        LocalDateTime start = range[0].atStartOfDay();
        LocalDateTime end = range[1].plusDays(1).atStartOfDay();

        List<SalesTrendVO> rows = statsMapper.salesTrend(start, end, normalized);
        Map<String, SalesTrendVO> rowMap = rows.stream()
                .collect(Collectors.toMap(SalesTrendVO::getStatDate, row -> row));

        List<SalesTrendVO> result = new ArrayList<>();
        if ("month".equals(normalized)) {
            LocalDate cursor = range[0].withDayOfMonth(1);
            LocalDate last = range[1].withDayOfMonth(1);
            while (!cursor.isAfter(last)) {
                String key = cursor.format(MONTH_FORMATTER);
                result.add(rowMap.getOrDefault(key, zeroTrend(key)));
                cursor = cursor.plusMonths(1);
            }
        } else {
            LocalDate cursor = range[0];
            while (!cursor.isAfter(range[1])) {
                String key = cursor.toString();
                result.add(rowMap.getOrDefault(key, zeroTrend(key)));
                cursor = cursor.plusDays(1);
            }
        }
        return result;
    }

    @Override
    public List<CategorySalesVO> categorySales(LocalDate startDate, LocalDate endDate) {
        LocalDate[] range = resolveRange(startDate, endDate);
        return statsMapper.categorySales(range[0].atStartOfDay(), range[1].plusDays(1).atStartOfDay());
    }

    @Override
    public List<TopProductVO> topProducts(LocalDate startDate, LocalDate endDate, Integer limit) {
        LocalDate[] range = resolveRange(startDate, endDate);
        int safeLimit = limit == null || limit < 1 ? 5 : Math.min(limit, 20);
        return statsMapper.topProducts(range[0].atStartOfDay(), range[1].plusDays(1).atStartOfDay(), safeLimit);
    }

    @Override
    public List<OrderStatusVO> orderStatus(LocalDate startDate, LocalDate endDate) {
        LocalDate[] range = resolveRange(startDate, endDate);
        List<OrderStatusVO> rows = statsMapper.orderStatus(
                range[0].atStartOfDay(), range[1].plusDays(1).atStartOfDay());
        Map<Integer, Long> counts = rows.stream()
                .collect(Collectors.toMap(OrderStatusVO::getStatus, OrderStatusVO::getOrderCount));

        List<OrderStatusVO> result = new ArrayList<>();
        for (int status = 0; status <= 4; status++) {
            OrderStatusVO vo = new OrderStatusVO();
            vo.setStatus(status);
            vo.setOrderCount(counts.getOrDefault(status, 0L));
            result.add(vo);
        }
        return result;
    }

    private LocalDate[] resolveRange(LocalDate startDate, LocalDate endDate) {
        LocalDate end = endDate == null ? LocalDate.now() : endDate;
        LocalDate start = startDate == null ? end.minusDays(29) : startDate;
        if (start.isAfter(end)) {
            LocalDate tmp = start;
            start = end;
            end = tmp;
        }
        return new LocalDate[]{start, end};
    }

    private SalesTrendVO zeroTrend(String statDate) {
        SalesTrendVO vo = new SalesTrendVO();
        vo.setStatDate(statDate);
        vo.setOrderCount(0L);
        vo.setSalesAmount(BigDecimal.ZERO);
        return vo;
    }

    private BigDecimal nullToZero(BigDecimal value) {
        return value == null ? BigDecimal.ZERO : value;
    }

    private Long nullToZero(Long value) {
        return value == null ? 0L : value;
    }
}
