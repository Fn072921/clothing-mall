package com.example.clothing.dto;

import jakarta.validation.Valid;
import lombok.Data;

import java.util.List;

@Data
public class OrderPreviewDTO {

    private Boolean fromCart = false;

    @Valid
    private List<OrderItemRequest> items;
}
