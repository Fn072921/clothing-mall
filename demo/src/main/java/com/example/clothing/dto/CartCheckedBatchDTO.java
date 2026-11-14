package com.example.clothing.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import lombok.Data;

import java.util.List;

@Data
public class CartCheckedBatchDTO {

    @NotEmpty(message = "请选择购物车商品")
    private List<Long> ids;

    @NotNull(message = "请选择勾选状态")
    @Min(value = 0, message = "勾选状态参数不正确")
    @Max(value = 1, message = "勾选状态参数不正确")
    private Integer checked;
}
