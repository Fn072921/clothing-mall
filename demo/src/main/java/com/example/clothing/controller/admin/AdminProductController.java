package com.example.clothing.controller.admin;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.Result;
import com.example.clothing.dto.ColorSaveDTO;
import com.example.clothing.dto.ProductQueryDTO;
import com.example.clothing.dto.ProductSaveDTO;
import com.example.clothing.dto.ProductUpdateDTO;
import com.example.clothing.dto.SizeSaveDTO;
import com.example.clothing.dto.SkuBatchUpdateDTO;
import com.example.clothing.dto.StatusUpdateDTO;
import com.example.clothing.service.ProductService;
import com.example.clothing.vo.ProductDetailVO;
import com.example.clothing.vo.ProductListVO;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/products")
@RequiredArgsConstructor
public class AdminProductController {

    private final ProductService productService;

    @GetMapping
    public Result<PageResult<ProductListVO>> list(@ModelAttribute ProductQueryDTO query) {
        return Result.success(productService.adminPage(query));
    }

    @GetMapping("/{id}")
    public Result<ProductDetailVO> detail(@PathVariable Long id) {
        return Result.success(productService.adminDetail(id));
    }

    @PostMapping
    public Result<Long> create(@Valid @RequestBody ProductSaveDTO dto) {
        return Result.success(productService.create(dto));
    }

    @PutMapping("/{id}")
    public Result<Void> update(@PathVariable Long id, @Valid @RequestBody ProductUpdateDTO dto) {
        productService.update(id, dto);
        return Result.success();
    }

    @PutMapping("/{id}/status")
    public Result<Void> updateStatus(@PathVariable Long id, @Valid @RequestBody StatusUpdateDTO dto) {
        productService.updateStatus(id, dto.getStatus());
        return Result.success();
    }

    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        productService.delete(id);
        return Result.success();
    }

    @PostMapping("/{id}/colors")
    public Result<Long> addColor(@PathVariable Long id, @Valid @RequestBody ColorSaveDTO dto) {
        return Result.success(productService.addColor(id, dto));
    }

    @DeleteMapping("/{productId}/colors/{colorId}")
    public Result<Void> deleteColor(@PathVariable Long productId, @PathVariable Long colorId) {
        productService.deleteColor(productId, colorId);
        return Result.success();
    }

    @PostMapping("/{id}/sizes")
    public Result<Long> addSize(@PathVariable Long id, @Valid @RequestBody SizeSaveDTO dto) {
        return Result.success(productService.addSize(id, dto));
    }

    @DeleteMapping("/{productId}/sizes/{sizeId}")
    public Result<Void> deleteSize(@PathVariable Long productId, @PathVariable Long sizeId) {
        productService.deleteSize(productId, sizeId);
        return Result.success();
    }

    @PutMapping("/{id}/skus/batch")
    public Result<Void> batchSaveSkus(@PathVariable Long id, @Valid @RequestBody SkuBatchUpdateDTO dto) {
        productService.batchSaveSkus(id, dto);
        return Result.success();
    }
}
