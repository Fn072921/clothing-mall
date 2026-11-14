package com.example.clothing.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;

@Data
public class ProductUpdateDTO {

    @NotNull(message = "请选择商品分类")
    private Long categoryId;

    @NotBlank(message = "请输入商品名称")
    @Size(max = 100, message = "商品名称不能超过 100 个字符")
    private String name;

    @Size(max = 200, message = "副标题不能超过 200 个字符")
    private String subtitle;

    @Size(max = 255, message = "主图地址过长")
    private String mainImage;

    private String detail;

    private Integer status = 1;

    private Integer sort = 0;
}
