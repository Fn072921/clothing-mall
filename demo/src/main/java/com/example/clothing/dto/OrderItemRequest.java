package com.example.clothing.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

@Data
public class OrderItemRequest {

    @NotNull(message = "请选择商品规格")
    private Long skuId;

    @NotNull(message = "请输入购买数量")
    @Min(value = 1, message = "购买数量至少为 1")
    @Max(value = 99, message = "购买数量不能超过 99")
    private Integer quantity;
}
