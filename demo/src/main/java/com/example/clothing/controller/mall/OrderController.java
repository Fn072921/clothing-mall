package com.example.clothing.controller.mall;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.Result;
import com.example.clothing.context.UserContext;
import com.example.clothing.dto.OrderCreateDTO;
import com.example.clothing.dto.OrderPreviewDTO;
import com.example.clothing.dto.OrderQueryDTO;
import com.example.clothing.dto.PayDTO;
import com.example.clothing.service.OrderService;
import com.example.clothing.vo.OrderDetailVO;
import com.example.clothing.vo.OrderListVO;
import com.example.clothing.vo.OrderPreviewVO;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/orders")
@RequiredArgsConstructor
public class OrderController {

    private final OrderService orderService;

    @PostMapping("/preview")
    public Result<OrderPreviewVO> preview(@Valid @RequestBody OrderPreviewDTO dto) {
        return Result.success(orderService.preview(UserContext.getUserId(), dto));
    }

    @PostMapping
    public Result<String> create(@Valid @RequestBody OrderCreateDTO dto) {
        return Result.success(orderService.create(UserContext.getUserId(), dto));
    }

    @GetMapping
    public Result<PageResult<OrderListVO>> list(@ModelAttribute OrderQueryDTO query) {
        return Result.success(orderService.userPage(UserContext.getUserId(), query));
    }

    @GetMapping("/{orderNo}")
    public Result<OrderDetailVO> detail(@PathVariable String orderNo) {
        return Result.success(orderService.userDetail(UserContext.getUserId(), orderNo));
    }

    @PostMapping("/{orderNo}/pay")
    public Result<Void> pay(@PathVariable String orderNo, @Valid @RequestBody PayDTO dto) {
        orderService.pay(UserContext.getUserId(), orderNo, dto.getPayType());
        return Result.success();
    }

    @PutMapping("/{orderNo}/cancel")
    public Result<Void> cancel(@PathVariable String orderNo) {
        orderService.cancel(UserContext.getUserId(), orderNo);
        return Result.success();
    }

    @PutMapping("/{orderNo}/confirm")
    public Result<Void> confirm(@PathVariable String orderNo) {
        orderService.confirm(UserContext.getUserId(), orderNo);
        return Result.success();
    }
}
