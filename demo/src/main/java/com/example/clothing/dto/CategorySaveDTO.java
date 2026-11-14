package com.example.clothing.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class CategorySaveDTO {

    @NotBlank(message = "请输入分类名称")
    @Size(max = 50, message = "分类名称不能超过 50 个字符")
    private String name;

    @NotNull(message = "请选择父分类")
    private Long parentId = 0L;

    @NotNull(message = "请输入排序值")
    private Integer sort = 0;

    @NotNull(message = "请选择分类状态")
    private Integer status = 1;
}
