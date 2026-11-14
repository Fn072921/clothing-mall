package com.example.clothing.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class ShipDTO {

    @NotBlank(message = "请输入物流公司")
    @Size(max = 50, message = "物流公司不能超过 50 个字符")
    private String logisticsCompany;

    @NotBlank(message = "请输入物流单号")
    @Size(max = 50, message = "物流单号不能超过 50 个字符")
    private String logisticsNo;
}
