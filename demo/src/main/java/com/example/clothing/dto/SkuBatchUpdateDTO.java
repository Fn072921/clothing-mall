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
public class SkuBatchUpdateDTO {

    @Valid
    @NotEmpty(message = "请至少提交一个 SKU")
    private List<Item> skus;

    @Data
    public static class Item {

        private Long id;

        @NotNull(message = "请选择颜色")
        private Long colorId;

        @NotNull(message = "请选择尺码")
        private Long sizeId;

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
