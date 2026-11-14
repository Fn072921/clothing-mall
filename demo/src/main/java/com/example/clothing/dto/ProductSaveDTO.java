package com.example.clothing.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

@Data
public class ProductSaveDTO {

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

    @Valid
    @NotEmpty(message = "请至少添加一个颜色")
    private List<ColorItem> colors;

    @Valid
    @NotEmpty(message = "请至少添加一个尺码")
    private List<SizeItem> sizes;

    @Valid
    @NotEmpty(message = "请至少配置一个 SKU")
    private List<SkuItem> skus;

    @Data
    public static class ColorItem {

        @NotBlank(message = "请输入颜色名称")
        @Size(max = 30, message = "颜色名称不能超过 30 个字符")
        private String name;

        @Size(max = 255, message = "颜色图片地址过长")
        private String image;

        private Integer sort = 0;
    }

    @Data
    public static class SizeItem {

        @NotBlank(message = "请输入尺码名称")
        @Size(max = 30, message = "尺码名称不能超过 30 个字符")
        private String name;

        private Integer sort = 0;
    }

    @Data
    public static class SkuItem {

        @NotBlank(message = "请选择颜色")
        private String colorName;

        @NotBlank(message = "请选择尺码")
        private String sizeName;

        @NotBlank(message = "请输入 SKU 编码")
        @Size(max = 64, message = "SKU 编码不能超过 64 个字符")
        private String skuCode;

        @NotNull(message = "请输入 SKU 价格")
        @DecimalMin(value = "0.01", message = "SKU 价格必须大于 0")
        private BigDecimal price;

        @NotNull(message = "请输入 SKU 库存")
        @Min(value = 0, message = "库存不能为负数")
        private Integer stock;

        private Integer status = 1;
    }
}
