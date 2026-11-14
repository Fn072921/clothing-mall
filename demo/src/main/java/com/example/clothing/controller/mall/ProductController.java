package com.example.clothing.controller.mall;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.Result;
import com.example.clothing.dto.ProductQueryDTO;
import com.example.clothing.service.ProductService;
import com.example.clothing.vo.ProductDetailVO;
import com.example.clothing.vo.ProductListVO;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/products")
@RequiredArgsConstructor
public class ProductController {

    private final ProductService productService;

    @GetMapping
    public Result<PageResult<ProductListVO>> list(@ModelAttribute ProductQueryDTO query) {
        return Result.success(productService.mallPage(query));
    }

    @GetMapping("/{id}")
    public Result<ProductDetailVO> detail(@PathVariable Long id) {
        return Result.success(productService.mallDetail(id));
    }
}
