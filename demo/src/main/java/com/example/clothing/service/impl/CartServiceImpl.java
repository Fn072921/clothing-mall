package com.example.clothing.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.dto.CartAddDTO;
import com.example.clothing.dto.CartCheckedBatchDTO;
import com.example.clothing.dto.CartUpdateDTO;
import com.example.clothing.entity.CartItem;
import com.example.clothing.entity.Product;
import com.example.clothing.entity.ProductColor;
import com.example.clothing.entity.ProductSize;
import com.example.clothing.entity.ProductSku;
import com.example.clothing.mapper.CartItemMapper;
import com.example.clothing.mapper.ProductColorMapper;
import com.example.clothing.mapper.ProductMapper;
import com.example.clothing.mapper.ProductSizeMapper;
import com.example.clothing.mapper.ProductSkuMapper;
import com.example.clothing.service.CartService;
import com.example.clothing.vo.CartItemVO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class CartServiceImpl implements CartService {

    private final CartItemMapper cartItemMapper;
    private final ProductSkuMapper productSkuMapper;
    private final ProductMapper productMapper;
    private final ProductColorMapper productColorMapper;
    private final ProductSizeMapper productSizeMapper;

    @Override
    public List<CartItemVO> list(Long userId) {
        List<CartItem> cartItems = cartItemMapper.selectList(
                new LambdaQueryWrapper<CartItem>()
                        .eq(CartItem::getUserId, userId)
                        .orderByDesc(CartItem::getCreateTime)
                        .orderByDesc(CartItem::getId));
        if (cartItems.isEmpty()) {
            return List.of();
        }

        Set<Long> skuIds = cartItems.stream().map(CartItem::getSkuId).collect(Collectors.toSet());
        Map<Long, ProductSku> skuMap = productSkuMapper.selectBatchIds(skuIds).stream()
                .collect(Collectors.toMap(ProductSku::getId, sku -> sku));

        Set<Long> productIds = skuMap.values().stream()
                .map(ProductSku::getProductId)
                .filter(Objects::nonNull)
                .collect(Collectors.toSet());
        Map<Long, Product> productMap = productIds.isEmpty()
                ? Map.of()
                : productMapper.selectBatchIds(productIds).stream()
                .collect(Collectors.toMap(Product::getId, product -> product));

        Set<Long> colorIds = skuMap.values().stream()
                .map(ProductSku::getColorId)
                .filter(Objects::nonNull)
                .collect(Collectors.toSet());
        Map<Long, ProductColor> colorMap = colorIds.isEmpty()
                ? Map.of()
                : productColorMapper.selectBatchIds(colorIds).stream()
                .collect(Collectors.toMap(ProductColor::getId, color -> color));

        Set<Long> sizeIds = skuMap.values().stream()
                .map(ProductSku::getSizeId)
                .filter(Objects::nonNull)
                .collect(Collectors.toSet());
        Map<Long, ProductSize> sizeMap = sizeIds.isEmpty()
                ? Map.of()
                : productSizeMapper.selectBatchIds(sizeIds).stream()
                .collect(Collectors.toMap(ProductSize::getId, size -> size));

        List<CartItemVO> result = new ArrayList<>();
        for (CartItem cartItem : cartItems) {
            CartItemVO vo = new CartItemVO();
            vo.setId(cartItem.getId());
            vo.setSkuId(cartItem.getSkuId());
            vo.setQuantity(cartItem.getQuantity());
            vo.setChecked(cartItem.getChecked());

            ProductSku sku = skuMap.get(cartItem.getSkuId());
            if (sku == null) {
                vo.setPrice(BigDecimal.ZERO);
                vo.setStock(0);
                vo.setSubtotal(BigDecimal.ZERO);
                vo.setInvalid(true);
                vo.setInvalidReason("商品规格已失效");
                result.add(vo);
                continue;
            }

            Product product = productMap.get(sku.getProductId());
            ProductColor color = colorMap.get(sku.getColorId());
            ProductSize size = sizeMap.get(sku.getSizeId());

            vo.setProductId(sku.getProductId());
            vo.setProductName(product == null ? null : product.getName());
            vo.setProductImage(product == null ? null : product.getMainImage());
            vo.setColorName(color == null ? null : color.getName());
            vo.setSizeName(size == null ? null : size.getName());
            vo.setPrice(sku.getPrice());
            vo.setStock(sku.getStock());
            vo.setSubtotal(sku.getPrice().multiply(BigDecimal.valueOf(cartItem.getQuantity())));

            String invalidReason = null;
            if (product == null) {
                invalidReason = "商品已删除";
            } else if (product.getStatus() == null || product.getStatus() != 1) {
                invalidReason = "商品已下架";
            } else if (sku.getStatus() == null || sku.getStatus() != 1) {
                invalidReason = "商品规格已停用";
            } else if (sku.getStock() == null || sku.getStock() < cartItem.getQuantity()) {
                invalidReason = "库存不足";
            }
            vo.setInvalid(invalidReason != null);
            vo.setInvalidReason(invalidReason);
            result.add(vo);
        }
        return result;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void add(Long userId, CartAddDTO dto) {
        ProductSku sku = productSkuMapper.selectById(dto.getSkuId());
        if (sku == null || sku.getStatus() == null || sku.getStatus() != 1) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "商品规格不存在或已停用");
        }
        Product product = productMapper.selectById(sku.getProductId());
        if (product == null || product.getStatus() == null || product.getStatus() != 1) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "商品已下架");
        }

        CartItem existing = cartItemMapper.selectOne(
                new LambdaQueryWrapper<CartItem>()
                        .eq(CartItem::getUserId, userId)
                        .eq(CartItem::getSkuId, dto.getSkuId()));
        int newQuantity = dto.getQuantity() + (existing == null ? 0 : existing.getQuantity());
        if (newQuantity > 99) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "单个规格最多购买 99 件");
        }
        if (sku.getStock() == null || sku.getStock() < newQuantity) {
            throw new BusinessException(ResultCode.STOCK_NOT_ENOUGH);
        }

        if (existing == null) {
            CartItem cartItem = new CartItem();
            cartItem.setUserId(userId);
            cartItem.setSkuId(dto.getSkuId());
            cartItem.setQuantity(newQuantity);
            cartItem.setChecked(1);
            cartItemMapper.insert(cartItem);
        } else {
            existing.setQuantity(newQuantity);
            existing.setChecked(1);
            cartItemMapper.updateById(existing);
        }
    }

    @Override
    public void update(Long userId, Long id, CartUpdateDTO dto) {
        CartItem cartItem = requireOwned(userId, id);
        boolean changed = false;

        if (dto.getQuantity() != null) {
            ProductSku sku = productSkuMapper.selectById(cartItem.getSkuId());
            if (sku == null || sku.getStatus() == null || sku.getStatus() != 1) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "商品规格已停用");
            }
            if (sku.getStock() == null || sku.getStock() < dto.getQuantity()) {
                throw new BusinessException(ResultCode.STOCK_NOT_ENOUGH);
            }
            cartItem.setQuantity(dto.getQuantity());
            changed = true;
        }
        if (dto.getChecked() != null) {
            cartItem.setChecked(dto.getChecked());
            changed = true;
        }
        if (!changed) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "没有需要修改的内容");
        }
        cartItemMapper.updateById(cartItem);
    }

    @Override
    public void updateChecked(Long userId, CartCheckedBatchDTO dto) {
        if (dto.getIds() == null || dto.getIds().isEmpty()) {
            return;
        }
        cartItemMapper.update(null, new LambdaUpdateWrapper<CartItem>()
                .eq(CartItem::getUserId, userId)
                .in(CartItem::getId, dto.getIds())
                .set(CartItem::getChecked, dto.getChecked()));
    }

    @Override
    public void delete(Long userId, Long id) {
        requireOwned(userId, id);
        cartItemMapper.deleteById(id);
    }

    @Override
    public void deleteBatch(Long userId, List<Long> ids) {
        if (ids == null || ids.isEmpty()) {
            return;
        }
        cartItemMapper.delete(new LambdaQueryWrapper<CartItem>()
                .eq(CartItem::getUserId, userId)
                .in(CartItem::getId, ids));
    }

    private CartItem requireOwned(Long userId, Long id) {
        CartItem cartItem = cartItemMapper.selectById(id);
        if (cartItem == null || !userId.equals(cartItem.getUserId())) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "购物车商品不存在");
        }
        return cartItem;
    }
}
