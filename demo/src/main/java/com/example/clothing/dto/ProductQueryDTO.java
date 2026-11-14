package com.example.clothing.dto;

import lombok.Data;

@Data
public class ProductQueryDTO {

    private Integer pageNum = 1;
    private Integer pageSize = 12;
    private String keyword;
    private Long categoryId;
    private Integer status;
    private String sortBy = "default";
}
