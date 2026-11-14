package com.example.clothing.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import lombok.Data;

@Data
public class CartUpdateDTO {

    @Min(value = 1, message = "购买数量至少为 1")
    @Max(value = 99, message = "购买数量不能超过 99")
    private Integer quantity;

    @Min(value = 0, message = "勾选状态参数不正确")
    @Max(value = 1, message = "勾选状态参数不正确")
    private Integer checked;
}
