package com.example.clothing.service;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.dto.ColorSaveDTO;
import com.example.clothing.dto.ProductQueryDTO;
import com.example.clothing.dto.ProductSaveDTO;
import com.example.clothing.dto.ProductUpdateDTO;
import com.example.clothing.dto.SizeSaveDTO;
import com.example.clothing.dto.SkuBatchUpdateDTO;
import com.example.clothing.vo.ProductDetailVO;
import com.example.clothing.vo.ProductListVO;

public interface ProductService {

    PageResult<ProductListVO> mallPage(ProductQueryDTO query);

    ProductDetailVO mallDetail(Long id);

    PageResult<ProductListVO> adminPage(ProductQueryDTO query);

    ProductDetailVO adminDetail(Long id);

    Long create(ProductSaveDTO dto);

    void update(Long id, ProductUpdateDTO dto);

    void updateStatus(Long id, Integer status);

    void delete(Long id);

    Long addColor(Long productId, ColorSaveDTO dto);

    void deleteColor(Long productId, Long colorId);

    Long addSize(Long productId, SizeSaveDTO dto);

    void deleteSize(Long productId, Long sizeId);

    void batchSaveSkus(Long productId, SkuBatchUpdateDTO dto);

    void updateSkuStock(Long skuId, Integer stock);
}
