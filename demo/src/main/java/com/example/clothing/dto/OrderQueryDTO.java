package com.example.clothing.dto;

import lombok.Data;

@Data
public class OrderQueryDTO {

    private Integer pageNum = 1;
    private Integer pageSize = 10;
    private Integer status;
}
