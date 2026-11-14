package com.example.clothing.controller.admin;

import com.example.clothing.common.result.Result;
import com.example.clothing.dto.StockUpdateDTO;
import com.example.clothing.service.ProductService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/skus")
@RequiredArgsConstructor
public class AdminSkuController {

    private final ProductService productService;

    @PutMapping("/{id}/stock")
    public Result<Void> updateStock(@PathVariable Long id, @Valid @RequestBody StockUpdateDTO dto) {
        productService.updateSkuStock(id, dto.getStock());
        return Result.success();
    }
}
