package com.example.clothing.dto;

import lombok.Data;
import org.springframework.format.annotation.DateTimeFormat;

import java.time.LocalDate;

@Data
public class AdminOrderQueryDTO {

    private Integer pageNum = 1;
    private Integer pageSize = 10;
    private String orderNo;
    private Integer status;
    private String receiverPhone;

    @DateTimeFormat(pattern = "yyyy-MM-dd")
    private LocalDate startDate;

    @DateTimeFormat(pattern = "yyyy-MM-dd")
    private LocalDate endDate;
}
