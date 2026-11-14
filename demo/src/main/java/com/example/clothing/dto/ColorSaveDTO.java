package com.example.clothing.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class ColorSaveDTO {

    @NotBlank(message = "请输入颜色名称")
    @Size(max = 30, message = "颜色名称不能超过 30 个字符")
    private String name;

    @Size(max = 255, message = "颜色图片地址过长")
    private String image;

    private Integer sort = 0;
}
