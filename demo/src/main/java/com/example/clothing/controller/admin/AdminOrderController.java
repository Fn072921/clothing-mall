package com.example.clothing.controller.admin;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.Result;
import com.example.clothing.dto.AdminOrderQueryDTO;
import com.example.clothing.dto.ShipDTO;
import com.example.clothing.service.OrderService;
import com.example.clothing.vo.OrderDetailVO;
import com.example.clothing.vo.OrderListVO;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/orders")
@RequiredArgsConstructor
public class AdminOrderController {

    private final OrderService orderService;

    @GetMapping
    public Result<PageResult<OrderListVO>> list(@ModelAttribute AdminOrderQueryDTO query) {
        return Result.success(orderService.adminPage(query));
    }

    @GetMapping("/{orderNo}")
    public Result<OrderDetailVO> detail(@PathVariable String orderNo) {
        return Result.success(orderService.adminDetail(orderNo));
    }

    @PutMapping("/{orderNo}/ship")
    public Result<Void> ship(@PathVariable String orderNo, @Valid @RequestBody ShipDTO dto) {
        orderService.adminShip(orderNo, dto);
        return Result.success();
    }

    @PutMapping("/{orderNo}/cancel")
    public Result<Void> cancel(@PathVariable String orderNo) {
        orderService.adminCancel(orderNo);
        return Result.success();
    }
}
