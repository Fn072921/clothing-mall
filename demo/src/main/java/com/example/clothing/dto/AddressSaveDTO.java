package com.example.clothing.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class AddressSaveDTO {

    @NotBlank(message = "请输入收货人")
    @Size(max = 50, message = "收货人不能超过 50 个字符")
    private String receiver;

    @NotBlank(message = "请输入手机号")
    @Pattern(regexp = "^1[3-9]\\d{9}$", message = "手机号格式不正确")
    private String phone;

    @Size(max = 50, message = "省份不能超过 50 个字符")
    private String province;

    @Size(max = 50, message = "城市不能超过 50 个字符")
    private String city;

    @Size(max = 50, message = "区县不能超过 50 个字符")
    private String district;

    @NotBlank(message = "请输入详细地址")
    @Size(max = 200, message = "详细地址不能超过 200 个字符")
    private String detail;

    @Min(value = 0, message = "默认地址参数不正确")
    @Max(value = 1, message = "默认地址参数不正确")
    private Integer isDefault = 0;
}
