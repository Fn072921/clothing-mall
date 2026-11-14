package com.example.clothing.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class SizeSaveDTO {

    @NotBlank(message = "请输入尺码名称")
    @Size(max = 30, message = "尺码名称不能超过 30 个字符")
    private String name;

    private Integer sort = 0;
}
