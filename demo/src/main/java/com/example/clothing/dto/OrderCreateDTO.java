package com.example.clothing.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;
import lombok.EqualsAndHashCode;

@Data
@EqualsAndHashCode(callSuper = true)
public class OrderCreateDTO extends OrderPreviewDTO {

    @NotNull(message = "请选择收货地址")
    private Long addressId;

    @Size(max = 255, message = "订单备注不能超过 255 个字符")
    private String remark;
}
