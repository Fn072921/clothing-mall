package com.example.clothing.vo;

import lombok.Data;

import java.math.BigDecimal;
import java.util.List;

@Data
public class ProductDetailVO {

    private Long id;
    private Long categoryId;
    private String categoryName;
    private String name;
    private String subtitle;
    private String mainImage;
    private String detail;
    private BigDecimal minPrice;
    private BigDecimal maxPrice;
    private Integer sales;
    private Integer reviewCount;
    private BigDecimal avgRating;
    private Integer status;
    private List<ColorVO> colors;
    private List<SizeVO> sizes;
    private List<SkuVO> skus;

    @Data
    public static class ColorVO {
        private Long id;
        private String name;
        private String image;
        private Integer sort;
    }

    @Data
    public static class SizeVO {
        private Long id;
        private String name;
        private Integer sort;
    }

    @Data
    public static class SkuVO {
        private Long id;
        private Long colorId;
        private Long sizeId;
        private String skuCode;
        private BigDecimal price;
        private Integer stock;
        private Integer status;
    }
}
