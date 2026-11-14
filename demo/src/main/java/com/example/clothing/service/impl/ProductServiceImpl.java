package com.example.clothing.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.dto.ColorSaveDTO;
import com.example.clothing.dto.ProductQueryDTO;
import com.example.clothing.dto.ProductSaveDTO;
import com.example.clothing.dto.ProductUpdateDTO;
import com.example.clothing.dto.SizeSaveDTO;
import com.example.clothing.dto.SkuBatchUpdateDTO;
import com.example.clothing.entity.Category;
import com.example.clothing.entity.Product;
import com.example.clothing.entity.ProductColor;
import com.example.clothing.entity.ProductSize;
import com.example.clothing.entity.ProductSku;
import com.example.clothing.mapper.CategoryMapper;
import com.example.clothing.mapper.ProductColorMapper;
import com.example.clothing.mapper.ProductMapper;
import com.example.clothing.mapper.ProductSizeMapper;
import com.example.clothing.mapper.ProductSkuMapper;
import com.example.clothing.service.ProductService;
import com.example.clothing.vo.ProductDetailVO;
import com.example.clothing.vo.ProductListVO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class ProductServiceImpl implements ProductService {

    private final ProductMapper productMapper;
    private final ProductColorMapper productColorMapper;
    private final ProductSizeMapper productSizeMapper;
    private final ProductSkuMapper productSkuMapper;
    private final CategoryMapper categoryMapper;

    @Override
    public PageResult<ProductListVO> mallPage(ProductQueryDTO query) {
        Page<Product> page = new Page<>(safePageNum(query.getPageNum()), safePageSize(query.getPageSize()));
        LambdaQueryWrapper<Product> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(Product::getStatus, 1);
        applyFilters(wrapper, query, false);
        applySort(wrapper, query.getSortBy());

        IPage<Product> result = productMapper.selectPage(page, wrapper);
        return PageResult.of(toListVO(result.getRecords()), result.getTotal(), result.getCurrent(), result.getSize());
    }

    @Override
    public ProductDetailVO mallDetail(Long id) {
        Product product = productMapper.selectById(id);
        if (product == null || product.getStatus() == null || product.getStatus() != 1) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "商品不存在或已下架");
        }
        return toDetailVO(product);
    }

    @Override
    public PageResult<ProductListVO> adminPage(ProductQueryDTO query) {
        Page<Product> page = new Page<>(safePageNum(query.getPageNum()), safePageSize(query.getPageSize()));
        LambdaQueryWrapper<Product> wrapper = new LambdaQueryWrapper<>();
        applyFilters(wrapper, query, true);
        applySort(wrapper, query.getSortBy());

        IPage<Product> result = productMapper.selectPage(page, wrapper);
        return PageResult.of(toListVO(result.getRecords()), result.getTotal(), result.getCurrent(), result.getSize());
    }

    @Override
    public ProductDetailVO adminDetail(Long id) {
        Product product = productMapper.selectById(id);
        if (product == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "商品不存在");
        }
        return toDetailVO(product);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long create(ProductSaveDTO dto) {
        requireCategory(dto.getCategoryId());

        Set<String> colorNames = new LinkedHashSet<>();
        for (ProductSaveDTO.ColorItem item : dto.getColors()) {
            if (!colorNames.add(item.getName().trim())) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "颜色名称不能重复");
            }
        }
        Set<String> sizeNames = new LinkedHashSet<>();
        for (ProductSaveDTO.SizeItem item : dto.getSizes()) {
            if (!sizeNames.add(item.getName().trim())) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "尺码名称不能重复");
            }
        }

        Set<String> combinations = new HashSet<>();
        Set<String> skuCodes = new HashSet<>();
        BigDecimal minPrice = null;
        BigDecimal maxPrice = null;
        for (ProductSaveDTO.SkuItem item : dto.getSkus()) {
            String colorName = item.getColorName().trim();
            String sizeName = item.getSizeName().trim();
            if (!colorNames.contains(colorName)) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "SKU 颜色不属于该商品: " + colorName);
            }
            if (!sizeNames.contains(sizeName)) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "SKU 尺码不属于该商品: " + sizeName);
            }
            if (!combinations.add(colorName + "|" + sizeName)) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "SKU 组合重复: " + colorName + " / " + sizeName);
            }
            if (!skuCodes.add(item.getSkuCode().trim().toLowerCase())) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "SKU 编码重复: " + item.getSkuCode());
            }
            minPrice = minPrice == null ? item.getPrice() : minPrice.min(item.getPrice());
            maxPrice = maxPrice == null ? item.getPrice() : maxPrice.max(item.getPrice());
        }
        if (combinations.size() != colorNames.size() * sizeNames.size()) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "SKU 必须覆盖全部颜色与尺码组合");
        }

        Product product = new Product();
        product.setCategoryId(dto.getCategoryId());
        product.setName(dto.getName().trim());
        product.setSubtitle(dto.getSubtitle());
        product.setMainImage(dto.getMainImage());
        product.setDetail(dto.getDetail());
        product.setMinPrice(minPrice == null ? BigDecimal.ZERO : minPrice);
        product.setMaxPrice(maxPrice == null ? BigDecimal.ZERO : maxPrice);
        product.setSales(0);
        product.setReviewCount(0);
        product.setAvgRating(new BigDecimal("5.00"));
        product.setStatus(normalizeStatus(dto.getStatus()));
        product.setSort(dto.getSort() == null ? 0 : dto.getSort());
        productMapper.insert(product);

        Map<String, Long> colorIds = new LinkedHashMap<>();
        for (ProductSaveDTO.ColorItem item : dto.getColors()) {
            ProductColor color = new ProductColor();
            color.setProductId(product.getId());
            color.setName(item.getName().trim());
            color.setImage(item.getImage());
            color.setSort(item.getSort() == null ? 0 : item.getSort());
            productColorMapper.insert(color);
            colorIds.put(color.getName(), color.getId());
        }

        Map<String, Long> sizeIds = new LinkedHashMap<>();
        for (ProductSaveDTO.SizeItem item : dto.getSizes()) {
            ProductSize size = new ProductSize();
            size.setProductId(product.getId());
            size.setName(item.getName().trim());
            size.setSort(item.getSort() == null ? 0 : item.getSort());
            productSizeMapper.insert(size);
            sizeIds.put(size.getName(), size.getId());
        }

        for (ProductSaveDTO.SkuItem item : dto.getSkus()) {
            ProductSku sku = new ProductSku();
            sku.setProductId(product.getId());
            sku.setColorId(colorIds.get(item.getColorName().trim()));
            sku.setSizeId(sizeIds.get(item.getSizeName().trim()));
            sku.setSkuCode(item.getSkuCode().trim());
            sku.setPrice(item.getPrice());
            sku.setStock(item.getStock());
            sku.setSales(0);
            sku.setStatus(normalizeStatus(item.getStatus()));
            productSkuMapper.insert(sku);
        }

        return product.getId();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void update(Long id, ProductUpdateDTO dto) {
        Product product = requireProduct(id);
        requireCategory(dto.getCategoryId());

        product.setCategoryId(dto.getCategoryId());
        product.setName(dto.getName().trim());
        product.setSubtitle(dto.getSubtitle());
        product.setMainImage(dto.getMainImage());
        product.setDetail(dto.getDetail());
        product.setStatus(normalizeStatus(dto.getStatus()));
        product.setSort(dto.getSort() == null ? 0 : dto.getSort());
        productMapper.updateById(product);
    }

    @Override
    public void updateStatus(Long id, Integer status) {
        if (status == null || (status != 0 && status != 1)) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "商品状态参数不正确");
        }
        Product product = requireProduct(id);
        product.setStatus(status);
        productMapper.updateById(product);
    }

    @Override
    public void delete(Long id) {
        requireProduct(id);
        productMapper.deleteById(id);
    }

    @Override
    public Long addColor(Long productId, ColorSaveDTO dto) {
        requireProduct(productId);
        Long count = productColorMapper.selectCount(
                new LambdaQueryWrapper<ProductColor>()
                        .eq(ProductColor::getProductId, productId)
                        .eq(ProductColor::getName, dto.getName().trim()));
        if (count != null && count > 0) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "该颜色已存在");
        }

        ProductColor color = new ProductColor();
        color.setProductId(productId);
        color.setName(dto.getName().trim());
        color.setImage(dto.getImage());
        color.setSort(dto.getSort() == null ? 0 : dto.getSort());
        productColorMapper.insert(color);
        return color.getId();
    }

    @Override
    public void deleteColor(Long productId, Long colorId) {
        requireProduct(productId);
        ProductColor color = productColorMapper.selectById(colorId);
        if (color == null || !productId.equals(color.getProductId())) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "颜色不存在");
        }
        Long skuCount = productSkuMapper.selectCount(
                new LambdaQueryWrapper<ProductSku>().eq(ProductSku::getColorId, colorId));
        if (skuCount != null && skuCount > 0) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "该颜色下还有 SKU，不能删除");
        }
        productColorMapper.deleteById(colorId);
    }

    @Override
    public Long addSize(Long productId, SizeSaveDTO dto) {
        requireProduct(productId);
        Long count = productSizeMapper.selectCount(
                new LambdaQueryWrapper<ProductSize>()
                        .eq(ProductSize::getProductId, productId)
                        .eq(ProductSize::getName, dto.getName().trim()));
        if (count != null && count > 0) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "该尺码已存在");
        }

        ProductSize size = new ProductSize();
        size.setProductId(productId);
        size.setName(dto.getName().trim());
        size.setSort(dto.getSort() == null ? 0 : dto.getSort());
        productSizeMapper.insert(size);
        return size.getId();
    }

    @Override
    public void deleteSize(Long productId, Long sizeId) {
        requireProduct(productId);
        ProductSize size = productSizeMapper.selectById(sizeId);
        if (size == null || !productId.equals(size.getProductId())) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "尺码不存在");
        }
        Long skuCount = productSkuMapper.selectCount(
                new LambdaQueryWrapper<ProductSku>().eq(ProductSku::getSizeId, sizeId));
        if (skuCount != null && skuCount > 0) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "该尺码下还有 SKU，不能删除");
        }
        productSizeMapper.deleteById(sizeId);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void batchSaveSkus(Long productId, SkuBatchUpdateDTO dto) {
        requireProduct(productId);

        Map<Long, ProductColor> colors = productColorMapper.selectList(
                        new LambdaQueryWrapper<ProductColor>().eq(ProductColor::getProductId, productId))
                .stream().collect(Collectors.toMap(ProductColor::getId, color -> color));
        Map<Long, ProductSize> sizes = productSizeMapper.selectList(
                        new LambdaQueryWrapper<ProductSize>().eq(ProductSize::getProductId, productId))
                .stream().collect(Collectors.toMap(ProductSize::getId, size -> size));

        Set<String> combinations = new HashSet<>();
        Set<String> skuCodes = new HashSet<>();
        for (SkuBatchUpdateDTO.Item item : dto.getSkus()) {
            if (!colors.containsKey(item.getColorId())) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "颜色不属于该商品");
            }
            if (!sizes.containsKey(item.getSizeId())) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "尺码不属于该商品");
            }
            if (!combinations.add(item.getColorId() + "|" + item.getSizeId())) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "SKU 组合重复");
            }
            if (!skuCodes.add(item.getSkuCode().trim().toLowerCase())) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "SKU 编码重复: " + item.getSkuCode());
            }
        }

        for (SkuBatchUpdateDTO.Item item : dto.getSkus()) {
            if (item.getId() != null) {
                ProductSku sku = productSkuMapper.selectById(item.getId());
                if (sku == null || !productId.equals(sku.getProductId())) {
                    throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "SKU 不存在");
                }
                sku.setColorId(item.getColorId());
                sku.setSizeId(item.getSizeId());
                sku.setSkuCode(item.getSkuCode().trim());
                sku.setPrice(item.getPrice());
                sku.setStock(item.getStock());
                sku.setStatus(normalizeStatus(item.getStatus()));
                productSkuMapper.updateById(sku);
            } else {
                ProductSku sku = new ProductSku();
                sku.setProductId(productId);
                sku.setColorId(item.getColorId());
                sku.setSizeId(item.getSizeId());
                sku.setSkuCode(item.getSkuCode().trim());
                sku.setPrice(item.getPrice());
                sku.setStock(item.getStock());
                sku.setSales(0);
                sku.setStatus(normalizeStatus(item.getStatus()));
                productSkuMapper.insert(sku);
            }
        }

        recountPrice(productId);
    }

    @Override
    public void updateSkuStock(Long skuId, Integer stock) {
        ProductSku sku = productSkuMapper.selectById(skuId);
        if (sku == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "SKU 不存在");
        }
        sku.setStock(stock);
        productSkuMapper.updateById(sku);
    }

    private void applyFilters(LambdaQueryWrapper<Product> wrapper, ProductQueryDTO query, boolean admin) {
        if (StringUtils.hasText(query.getKeyword())) {
            String keyword = query.getKeyword().trim();
            wrapper.and(w -> w.like(Product::getName, keyword).or().like(Product::getSubtitle, keyword));
        }
        if (query.getCategoryId() != null) {
            wrapper.in(Product::getCategoryId, resolveCategoryIds(query.getCategoryId(), !admin));
        }
        if (admin && query.getStatus() != null) {
            wrapper.eq(Product::getStatus, query.getStatus());
        }
    }

    private void applySort(LambdaQueryWrapper<Product> wrapper, String sortBy) {
        switch (sortBy == null ? "default" : sortBy) {
            case "sales" -> wrapper.orderByDesc(Product::getSales);
            case "priceAsc" -> wrapper.orderByAsc(Product::getMinPrice);
            case "priceDesc" -> wrapper.orderByDesc(Product::getMinPrice);
            case "newest" -> wrapper.orderByDesc(Product::getCreateTime);
            default -> wrapper.orderByAsc(Product::getSort).orderByDesc(Product::getId);
        }
    }

    private List<Long> resolveCategoryIds(Long categoryId, boolean onlyEnabled) {
        Category category = categoryMapper.selectById(categoryId);
        if (category == null) {
            return List.of(-1L);
        }
        List<Long> ids = new ArrayList<>();
        ids.add(category.getId());
        if (category.getParentId() != null && category.getParentId() == 0L) {
            List<Category> children = categoryMapper.selectList(
                    new LambdaQueryWrapper<Category>()
                            .eq(Category::getParentId, categoryId)
                            .eq(onlyEnabled, Category::getStatus, 1));
            children.forEach(child -> ids.add(child.getId()));
        }
        return ids;
    }

    private List<ProductListVO> toListVO(List<Product> products) {
        if (products.isEmpty()) {
            return List.of();
        }

        Set<Long> productIds = products.stream().map(Product::getId).collect(Collectors.toSet());
        Set<Long> categoryIds = products.stream()
                .map(Product::getCategoryId)
                .filter(Objects::nonNull)
                .collect(Collectors.toSet());

        Map<Long, String> categoryNames = categoryIds.isEmpty()
                ? Map.of()
                : categoryMapper.selectBatchIds(categoryIds).stream()
                .collect(Collectors.toMap(Category::getId, Category::getName));

        Map<Long, List<String>> colorsByProduct = new HashMap<>();
        productColorMapper.selectList(
                        new LambdaQueryWrapper<ProductColor>()
                                .in(ProductColor::getProductId, productIds)
                                .orderByAsc(ProductColor::getSort)
                                .orderByAsc(ProductColor::getId))
                .forEach(color -> colorsByProduct
                        .computeIfAbsent(color.getProductId(), key -> new ArrayList<>())
                        .add(color.getName()));

        Map<Long, Integer> stockByProduct = new HashMap<>();
        productSkuMapper.selectList(
                        new LambdaQueryWrapper<ProductSku>().in(ProductSku::getProductId, productIds))
                .forEach(sku -> stockByProduct.merge(
                        sku.getProductId(),
                        sku.getStock() == null ? 0 : sku.getStock(),
                        Integer::sum));

        return products.stream().map(product -> {
            ProductListVO vo = new ProductListVO();
            vo.setId(product.getId());
            vo.setCategoryId(product.getCategoryId());
            vo.setCategoryName(categoryNames.getOrDefault(product.getCategoryId(), "未分类"));
            vo.setName(product.getName());
            vo.setSubtitle(product.getSubtitle());
            vo.setMainImage(product.getMainImage());
            vo.setMinPrice(product.getMinPrice());
            vo.setMaxPrice(product.getMaxPrice());
            vo.setSales(product.getSales());
            vo.setTotalStock(stockByProduct.getOrDefault(product.getId(), 0));
            vo.setStatus(product.getStatus());
            vo.setCreateTime(product.getCreateTime());
            vo.setColors(colorsByProduct.getOrDefault(product.getId(), List.of()));
            return vo;
        }).toList();
    }

    private ProductDetailVO toDetailVO(Product product) {
        ProductDetailVO vo = new ProductDetailVO();
        vo.setId(product.getId());
        vo.setCategoryId(product.getCategoryId());
        Category category = product.getCategoryId() == null ? null : categoryMapper.selectById(product.getCategoryId());
        vo.setCategoryName(category == null ? "未分类" : category.getName());
        vo.setName(product.getName());
        vo.setSubtitle(product.getSubtitle());
        vo.setMainImage(product.getMainImage());
        vo.setDetail(product.getDetail());
        vo.setMinPrice(product.getMinPrice());
        vo.setMaxPrice(product.getMaxPrice());
        vo.setSales(product.getSales());
        vo.setReviewCount(product.getReviewCount());
        vo.setAvgRating(product.getAvgRating());
        vo.setStatus(product.getStatus());

        List<ProductColor> colors = productColorMapper.selectList(
                new LambdaQueryWrapper<ProductColor>()
                        .eq(ProductColor::getProductId, product.getId())
                        .orderByAsc(ProductColor::getSort)
                        .orderByAsc(ProductColor::getId));
        vo.setColors(colors.stream().map(color -> {
            ProductDetailVO.ColorVO colorVO = new ProductDetailVO.ColorVO();
            colorVO.setId(color.getId());
            colorVO.setName(color.getName());
            colorVO.setImage(color.getImage());
            colorVO.setSort(color.getSort());
            return colorVO;
        }).toList());

        List<ProductSize> sizes = productSizeMapper.selectList(
                new LambdaQueryWrapper<ProductSize>()
                        .eq(ProductSize::getProductId, product.getId())
                        .orderByAsc(ProductSize::getSort)
                        .orderByAsc(ProductSize::getId));
        vo.setSizes(sizes.stream().map(size -> {
            ProductDetailVO.SizeVO sizeVO = new ProductDetailVO.SizeVO();
            sizeVO.setId(size.getId());
            sizeVO.setName(size.getName());
            sizeVO.setSort(size.getSort());
            return sizeVO;
        }).toList());

        List<ProductSku> skus = productSkuMapper.selectList(
                new LambdaQueryWrapper<ProductSku>()
                        .eq(ProductSku::getProductId, product.getId())
                        .orderByAsc(ProductSku::getId));
        vo.setSkus(skus.stream().map(sku -> {
            ProductDetailVO.SkuVO skuVO = new ProductDetailVO.SkuVO();
            skuVO.setId(sku.getId());
            skuVO.setColorId(sku.getColorId());
            skuVO.setSizeId(sku.getSizeId());
            skuVO.setSkuCode(sku.getSkuCode());
            skuVO.setPrice(sku.getPrice());
            skuVO.setStock(sku.getStock());
            skuVO.setStatus(sku.getStatus());
            return skuVO;
        }).toList());

        return vo;
    }

    private void recountPrice(Long productId) {
        List<ProductSku> skus = productSkuMapper.selectList(
                new LambdaQueryWrapper<ProductSku>().eq(ProductSku::getProductId, productId));
        BigDecimal minPrice = skus.stream()
                .map(ProductSku::getPrice)
                .filter(Objects::nonNull)
                .min(BigDecimal::compareTo)
                .orElse(BigDecimal.ZERO);
        BigDecimal maxPrice = skus.stream()
                .map(ProductSku::getPrice)
                .filter(Objects::nonNull)
                .max(BigDecimal::compareTo)
                .orElse(BigDecimal.ZERO);

        Product product = new Product();
        product.setId(productId);
        product.setMinPrice(minPrice);
        product.setMaxPrice(maxPrice);
        productMapper.updateById(product);
    }

    private Product requireProduct(Long id) {
        Product product = productMapper.selectById(id);
        if (product == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "商品不存在");
        }
        return product;
    }

    private void requireCategory(Long categoryId) {
        if (categoryId == null || categoryMapper.selectById(categoryId) == null) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "商品分类不存在");
        }
    }

    private int normalizeStatus(Integer status) {
        return status != null && status == 0 ? 0 : 1;
    }

    private int safePageNum(Integer pageNum) {
        return pageNum == null || pageNum < 1 ? 1 : pageNum;
    }

    private int safePageSize(Integer pageSize) {
        return pageSize == null || pageSize < 1 ? 12 : Math.min(pageSize, 100);
    }
}
