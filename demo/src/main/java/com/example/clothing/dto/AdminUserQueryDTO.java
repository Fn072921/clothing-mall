package com.example.clothing.dto;

import lombok.Data;

@Data
public class AdminUserQueryDTO {

    private Integer pageNum = 1;
    private Integer pageSize = 10;
    private String keyword;
    private String role;
    private Integer status;
}
