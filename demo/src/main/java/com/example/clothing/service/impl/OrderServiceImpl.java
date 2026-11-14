package com.example.clothing.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.example.clothing.common.enums.OrderStatus;
import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.common.util.OrderNoUtil;
import com.example.clothing.dto.AdminOrderQueryDTO;
import com.example.clothing.dto.OrderCreateDTO;
import com.example.clothing.dto.OrderItemRequest;
import com.example.clothing.dto.OrderPreviewDTO;
import com.example.clothing.dto.OrderQueryDTO;
import com.example.clothing.dto.ShipDTO;
import com.example.clothing.entity.Address;
import com.example.clothing.entity.CartItem;
import com.example.clothing.entity.Category;
import com.example.clothing.entity.Order;
import com.example.clothing.entity.OrderItem;
import com.example.clothing.entity.Product;
import com.example.clothing.entity.ProductColor;
import com.example.clothing.entity.ProductSize;
import com.example.clothing.entity.ProductSku;
import com.example.clothing.mapper.AddressMapper;
import com.example.clothing.mapper.CartItemMapper;
import com.example.clothing.mapper.CategoryMapper;
import com.example.clothing.mapper.OrderItemMapper;
import com.example.clothing.mapper.OrderMapper;
import com.example.clothing.mapper.ProductColorMapper;
import com.example.clothing.mapper.ProductMapper;
import com.example.clothing.mapper.ProductSizeMapper;
import com.example.clothing.mapper.ProductSkuMapper;
import com.example.clothing.service.OrderService;
import com.example.clothing.vo.AddressVO;
import com.example.clothing.vo.OrderDetailVO;
import com.example.clothing.vo.OrderItemPreviewVO;
import com.example.clothing.vo.OrderItemVO;
import com.example.clothing.vo.OrderListVO;
import com.example.clothing.vo.OrderPreviewVO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class OrderServiceImpl implements OrderService {

    private static final BigDecimal FREE_FREIGHT_THRESHOLD = new BigDecimal("99.00");
    private static final BigDecimal FREIGHT_AMOUNT = new BigDecimal("10.00");

    private final OrderMapper orderMapper;
    private final OrderItemMapper orderItemMapper;
    private final CartItemMapper cartItemMapper;
    private final AddressMapper addressMapper;
    private final ProductSkuMapper productSkuMapper;
    private final ProductMapper productMapper;
    private final ProductColorMapper productColorMapper;
    private final ProductSizeMapper productSizeMapper;
    private final CategoryMapper categoryMapper;

    @Override
    public OrderPreviewVO preview(Long userId, OrderPreviewDTO dto) {
        return buildPreview(resolveItems(userId, dto));
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public String create(Long userId, OrderCreateDTO dto) {
        Address address = addressMapper.selectById(dto.getAddressId());
        if (address == null || !userId.equals(address.getUserId())) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "收货地址不存在");
        }

        List<ResolvedItem> items = resolveItems(userId, dto);
        OrderPreviewVO preview = buildPreview(items);

        String orderNo = OrderNoUtil.generate(userId);
        Order order = new Order();
        order.setOrderNo(orderNo);
        order.setUserId(userId);
        order.setTotalAmount(preview.getTotalAmount());
        order.setFreightAmount(preview.getFreightAmount());
        order.setPayAmount(preview.getPayAmount());
        order.setStatus(OrderStatus.PENDING_PAYMENT.getCode());
        order.setReceiver(address.getReceiver());
        order.setPhone(address.getPhone());
        order.setAddressSnapshot(AddressVO.joinAddress(address));
        order.setRemark(dto.getRemark());
        orderMapper.insert(order);

        for (ResolvedItem item : items) {
            int affected = productSkuMapper.deductStock(item.skuId(), item.quantity());
            if (affected != 1) {
                throw new BusinessException(ResultCode.STOCK_NOT_ENOUGH.getCode(), "库存不足: " + item.productName());
            }
        }

        for (ResolvedItem item : items) {
            OrderItem orderItem = new OrderItem();
            orderItem.setOrderId(order.getId());
            orderItem.setOrderNo(orderNo);
            orderItem.setProductId(item.productId());
            orderItem.setSkuId(item.skuId());
            orderItem.setProductName(item.productName());
            orderItem.setProductImage(item.productImage());
            orderItem.setCategoryId(item.categoryId());
            orderItem.setCategoryName(item.categoryName());
            orderItem.setColorName(item.colorName());
            orderItem.setSizeName(item.sizeName());
            orderItem.setSkuCode(item.skuCode());
            orderItem.setPrice(item.price());
            orderItem.setQuantity(item.quantity());
            orderItem.setSubtotal(item.subtotal());
            orderItem.setIsReviewed(0);
            orderItemMapper.insert(orderItem);
        }

        if (Boolean.TRUE.equals(dto.getFromCart())) {
            List<Long> cartIds = items.stream()
                    .map(ResolvedItem::cartItemId)
                    .filter(Objects::nonNull)
                    .toList();
            if (!cartIds.isEmpty()) {
                cartItemMapper.deleteBatchIds(cartIds);
            }
        }

        return orderNo;
    }

    @Override
    public PageResult<OrderListVO> userPage(Long userId, OrderQueryDTO query) {
        Page<Order> page = new Page<>(safePageNum(query.getPageNum()), safePageSize(query.getPageSize()));
        LambdaQueryWrapper<Order> wrapper = new LambdaQueryWrapper<Order>()
                .eq(Order::getUserId, userId)
                .orderByDesc(Order::getCreateTime)
                .orderByDesc(Order::getId);
        if (query.getStatus() != null) {
            wrapper.eq(Order::getStatus, query.getStatus());
        }
        return buildPageResult(orderMapper.selectPage(page, wrapper));
    }

    @Override
    public PageResult<OrderListVO> adminPage(AdminOrderQueryDTO query) {
        Page<Order> page = new Page<>(safePageNum(query.getPageNum()), safePageSize(query.getPageSize()));
        LambdaQueryWrapper<Order> wrapper = new LambdaQueryWrapper<Order>()
                .orderByDesc(Order::getCreateTime)
                .orderByDesc(Order::getId);
        if (StringUtils.hasText(query.getOrderNo())) {
            wrapper.like(Order::getOrderNo, query.getOrderNo().trim());
        }
        if (query.getStatus() != null) {
            wrapper.eq(Order::getStatus, query.getStatus());
        }
        if (StringUtils.hasText(query.getReceiverPhone())) {
            wrapper.like(Order::getPhone, query.getReceiverPhone().trim());
        }
        if (query.getStartDate() != null) {
            wrapper.ge(Order::getCreateTime, query.getStartDate().atStartOfDay());
        }
        if (query.getEndDate() != null) {
            wrapper.lt(Order::getCreateTime, query.getEndDate().plusDays(1).atStartOfDay());
        }
        return buildPageResult(orderMapper.selectPage(page, wrapper));
    }

    private PageResult<OrderListVO> buildPageResult(IPage<Order> result) {
        List<Order> orders = result.getRecords();
        if (orders.isEmpty()) {
            return PageResult.of(List.<OrderListVO>of(), result.getTotal(), result.getCurrent(), result.getSize());
        }

        List<Long> orderIds = orders.stream().map(Order::getId).toList();
        Map<Long, List<OrderItem>> itemsByOrder = orderItemMapper.selectList(
                        new LambdaQueryWrapper<OrderItem>()
                                .in(OrderItem::getOrderId, orderIds)
                                .orderByAsc(OrderItem::getId))
                .stream()
                .collect(Collectors.groupingBy(OrderItem::getOrderId));

        List<OrderListVO> voList = orders.stream().map(order -> {
            List<OrderItem> items = itemsByOrder.getOrDefault(order.getId(), List.of());
            OrderListVO vo = new OrderListVO();
            vo.setOrderNo(order.getOrderNo());
            vo.setStatus(order.getStatus());
            vo.setTotalAmount(order.getTotalAmount());
            vo.setFreightAmount(order.getFreightAmount());
            vo.setPayAmount(order.getPayAmount());
            vo.setReceiver(order.getReceiver());
            vo.setPhone(order.getPhone());
            vo.setCreateTime(order.getCreateTime());
            vo.setItemCount(items.stream().mapToInt(OrderItem::getQuantity).sum());
            vo.setItems(items.stream().map(this::toOrderItemVO).toList());
            return vo;
        }).toList();

        return PageResult.of(voList, result.getTotal(), result.getCurrent(), result.getSize());
    }

    @Override
    public OrderDetailVO userDetail(Long userId, String orderNo) {
        Order order = requireUserOrder(userId, orderNo);
        List<OrderItem> items = orderItemMapper.selectList(
                new LambdaQueryWrapper<OrderItem>()
                        .eq(OrderItem::getOrderId, order.getId())
                        .orderByAsc(OrderItem::getId));
        return toDetailVO(order, items);
    }

    @Override
    public OrderDetailVO adminDetail(String orderNo) {
        Order order = requireOrder(orderNo);
        List<OrderItem> items = orderItemMapper.selectList(
                new LambdaQueryWrapper<OrderItem>()
                        .eq(OrderItem::getOrderId, order.getId())
                        .orderByAsc(OrderItem::getId));
        return toDetailVO(order, items);
    }

    @Override
    public void adminShip(String orderNo, ShipDTO dto) {
        Order order = requireOrder(orderNo);
        if (order.getStatus() == null || order.getStatus() != OrderStatus.PENDING_SHIPMENT.getCode()) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        int affected = orderMapper.update(null, new LambdaUpdateWrapper<Order>()
                .eq(Order::getId, order.getId())
                .eq(Order::getStatus, OrderStatus.PENDING_SHIPMENT.getCode())
                .set(Order::getStatus, OrderStatus.PENDING_RECEIPT.getCode())
                .set(Order::getLogisticsCompany, dto.getLogisticsCompany().trim())
                .set(Order::getLogisticsNo, dto.getLogisticsNo().trim())
                .set(Order::getShipTime, LocalDateTime.now()));
        if (affected != 1) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void adminCancel(String orderNo) {
        Order order = requireOrder(orderNo);
        if (order.getStatus() == null
                || (order.getStatus() != OrderStatus.PENDING_PAYMENT.getCode()
                && order.getStatus() != OrderStatus.PENDING_SHIPMENT.getCode())) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        int originalStatus = order.getStatus();
        int affected = orderMapper.update(null, new LambdaUpdateWrapper<Order>()
                .eq(Order::getId, order.getId())
                .in(Order::getStatus,
                        OrderStatus.PENDING_PAYMENT.getCode(),
                        OrderStatus.PENDING_SHIPMENT.getCode())
                .set(Order::getStatus, OrderStatus.CANCELLED.getCode())
                .set(Order::getCancelTime, LocalDateTime.now()));
        if (affected != 1) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        List<OrderItem> items = orderItemMapper.selectList(
                new LambdaQueryWrapper<OrderItem>().eq(OrderItem::getOrderId, order.getId()));
        for (OrderItem item : items) {
            productSkuMapper.restoreStock(item.getSkuId(), item.getQuantity());
        }
        if (originalStatus == OrderStatus.PENDING_SHIPMENT.getCode()) {
            for (OrderItem item : items) {
                productMapper.decreaseSales(item.getProductId(), item.getQuantity());
            }
        }
    }

    private Order requireOrder(String orderNo) {
        Order order = orderMapper.selectOne(
                new LambdaQueryWrapper<Order>().eq(Order::getOrderNo, orderNo));
        if (order == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "订单不存在");
        }
        return order;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void pay(Long userId, String orderNo, Integer payType) {
        if (payType == null || (payType != 1 && payType != 2)) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "支付方式参数不正确");
        }
        Order order = requireUserOrder(userId, orderNo);
        if (order.getStatus() == null || order.getStatus() != OrderStatus.PENDING_PAYMENT.getCode()) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        int affected = orderMapper.update(null, new LambdaUpdateWrapper<Order>()
                .eq(Order::getId, order.getId())
                .eq(Order::getStatus, OrderStatus.PENDING_PAYMENT.getCode())
                .set(Order::getStatus, OrderStatus.PENDING_SHIPMENT.getCode())
                .set(Order::getPayType, payType)
                .set(Order::getPayTime, LocalDateTime.now()));
        if (affected != 1) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        List<OrderItem> items = orderItemMapper.selectList(
                new LambdaQueryWrapper<OrderItem>().eq(OrderItem::getOrderId, order.getId()));
        for (OrderItem item : items) {
            productMapper.increaseSales(item.getProductId(), item.getQuantity());
        }
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void cancel(Long userId, String orderNo) {
        Order order = requireUserOrder(userId, orderNo);
        if (order.getStatus() == null || order.getStatus() != OrderStatus.PENDING_PAYMENT.getCode()) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        int affected = orderMapper.update(null, new LambdaUpdateWrapper<Order>()
                .eq(Order::getId, order.getId())
                .eq(Order::getStatus, OrderStatus.PENDING_PAYMENT.getCode())
                .set(Order::getStatus, OrderStatus.CANCELLED.getCode())
                .set(Order::getCancelTime, LocalDateTime.now()));
        if (affected != 1) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        List<OrderItem> items = orderItemMapper.selectList(
                new LambdaQueryWrapper<OrderItem>().eq(OrderItem::getOrderId, order.getId()));
        for (OrderItem item : items) {
            productSkuMapper.restoreStock(item.getSkuId(), item.getQuantity());
        }
    }

    @Override
    public void confirm(Long userId, String orderNo) {
        Order order = requireUserOrder(userId, orderNo);
        if (order.getStatus() == null || order.getStatus() != OrderStatus.PENDING_RECEIPT.getCode()) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }

        int affected = orderMapper.update(null, new LambdaUpdateWrapper<Order>()
                .eq(Order::getId, order.getId())
                .eq(Order::getStatus, OrderStatus.PENDING_RECEIPT.getCode())
                .set(Order::getStatus, OrderStatus.COMPLETED.getCode())
                .set(Order::getFinishTime, LocalDateTime.now()));
        if (affected != 1) {
            throw new BusinessException(ResultCode.ORDER_STATUS_ERROR);
        }
    }

    private List<ResolvedItem> resolveItems(Long userId, OrderPreviewDTO dto) {
        Map<Long, Integer> quantityBySku = new LinkedHashMap<>();
        Map<Long, Long> cartIdBySku = new HashMap<>();

        if (Boolean.TRUE.equals(dto.getFromCart())) {
            List<CartItem> checkedItems = cartItemMapper.selectList(
                    new LambdaQueryWrapper<CartItem>()
                            .eq(CartItem::getUserId, userId)
                            .eq(CartItem::getChecked, 1));
            if (checkedItems.isEmpty()) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "请选择要结算的商品");
            }
            for (CartItem cartItem : checkedItems) {
                quantityBySku.put(cartItem.getSkuId(), cartItem.getQuantity());
                cartIdBySku.put(cartItem.getSkuId(), cartItem.getId());
            }
        } else {
            if (dto.getItems() == null || dto.getItems().isEmpty()) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "请选择要购买的商品");
            }
            for (OrderItemRequest request : dto.getItems()) {
                quantityBySku.merge(request.getSkuId(), request.getQuantity(), Integer::sum);
            }
        }

        if (quantityBySku.isEmpty()) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "请选择要购买的商品");
        }
        for (Integer quantity : quantityBySku.values()) {
            if (quantity == null || quantity < 1 || quantity > 99) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "购买数量不正确");
            }
        }

        Set<Long> skuIds = quantityBySku.keySet();
        Map<Long, ProductSku> skuMap = productSkuMapper.selectBatchIds(skuIds).stream()
                .collect(Collectors.toMap(ProductSku::getId, sku -> sku));
        if (skuMap.size() != skuIds.size()) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "部分商品规格已失效");
        }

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

        Set<Long> categoryIds = productMap.values().stream()
                .map(Product::getCategoryId)
                .filter(Objects::nonNull)
                .collect(Collectors.toSet());
        Map<Long, Category> categoryMap = categoryIds.isEmpty()
                ? Map.of()
                : categoryMapper.selectBatchIds(categoryIds).stream()
                .collect(Collectors.toMap(Category::getId, category -> category));

        List<ResolvedItem> resolved = new ArrayList<>();
        for (Map.Entry<Long, Integer> entry : quantityBySku.entrySet()) {
            Long skuId = entry.getKey();
            Integer quantity = entry.getValue();
            ProductSku sku = skuMap.get(skuId);
            Product product = productMap.get(sku.getProductId());
            String productName = product == null ? "商品" : product.getName();

            if (product == null || product.getStatus() == null || product.getStatus() != 1) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "商品已下架: " + productName);
            }
            if (sku.getStatus() == null || sku.getStatus() != 1) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "商品规格已停用: " + productName);
            }
            if (sku.getStock() == null || sku.getStock() < quantity) {
                throw new BusinessException(ResultCode.STOCK_NOT_ENOUGH.getCode(), "库存不足: " + productName);
            }

            ProductColor color = colorMap.get(sku.getColorId());
            ProductSize size = sizeMap.get(sku.getSizeId());
            Category category = categoryMap.get(product.getCategoryId());
            BigDecimal subtotal = sku.getPrice().multiply(BigDecimal.valueOf(quantity));

            resolved.add(new ResolvedItem(
                    skuId,
                    product.getId(),
                    product.getCategoryId(),
                    product.getName(),
                    product.getMainImage(),
                    category == null ? "未分类" : category.getName(),
                    color == null ? null : color.getName(),
                    size == null ? null : size.getName(),
                    sku.getSkuCode(),
                    sku.getPrice(),
                    quantity,
                    subtotal,
                    sku.getStock(),
                    cartIdBySku.get(skuId)));
        }

        resolved.sort(Comparator.comparing(ResolvedItem::skuId));
        return resolved;
    }

    private OrderPreviewVO buildPreview(List<ResolvedItem> items) {
        BigDecimal totalAmount = items.stream()
                .map(ResolvedItem::subtotal)
                .reduce(BigDecimal.ZERO, BigDecimal::add);
        BigDecimal freightAmount = totalAmount.compareTo(FREE_FREIGHT_THRESHOLD) >= 0
                ? BigDecimal.ZERO
                : FREIGHT_AMOUNT;

        OrderPreviewVO vo = new OrderPreviewVO();
        vo.setItems(items.stream().map(item -> {
            OrderItemPreviewVO itemVO = new OrderItemPreviewVO();
            itemVO.setSkuId(item.skuId());
            itemVO.setProductId(item.productId());
            itemVO.setProductName(item.productName());
            itemVO.setProductImage(item.productImage());
            itemVO.setColorName(item.colorName());
            itemVO.setSizeName(item.sizeName());
            itemVO.setSkuCode(item.skuCode());
            itemVO.setPrice(item.price());
            itemVO.setQuantity(item.quantity());
            itemVO.setSubtotal(item.subtotal());
            itemVO.setStock(item.stock());
            return itemVO;
        }).toList());
        vo.setTotalAmount(totalAmount);
        vo.setFreightAmount(freightAmount);
        vo.setPayAmount(totalAmount.add(freightAmount));
        return vo;
    }

    private OrderDetailVO toDetailVO(Order order, List<OrderItem> items) {
        OrderDetailVO vo = new OrderDetailVO();
        vo.setOrderNo(order.getOrderNo());
        vo.setStatus(order.getStatus());
        vo.setTotalAmount(order.getTotalAmount());
        vo.setFreightAmount(order.getFreightAmount());
        vo.setPayAmount(order.getPayAmount());
        vo.setPayType(order.getPayType());
        vo.setReceiver(order.getReceiver());
        vo.setPhone(order.getPhone());
        vo.setAddressSnapshot(order.getAddressSnapshot());
        vo.setRemark(order.getRemark());
        vo.setLogisticsCompany(order.getLogisticsCompany());
        vo.setLogisticsNo(order.getLogisticsNo());
        vo.setPayTime(order.getPayTime());
        vo.setShipTime(order.getShipTime());
        vo.setFinishTime(order.getFinishTime());
        vo.setCancelTime(order.getCancelTime());
        vo.setCreateTime(order.getCreateTime());
        vo.setItems(items.stream().map(this::toOrderItemVO).toList());
        return vo;
    }

    private OrderItemVO toOrderItemVO(OrderItem item) {
        OrderItemVO vo = new OrderItemVO();
        vo.setProductId(item.getProductId());
        vo.setSkuId(item.getSkuId());
        vo.setProductName(item.getProductName());
        vo.setProductImage(item.getProductImage());
        vo.setColorName(item.getColorName());
        vo.setSizeName(item.getSizeName());
        vo.setSkuCode(item.getSkuCode());
        vo.setPrice(item.getPrice());
        vo.setQuantity(item.getQuantity());
        vo.setSubtotal(item.getSubtotal());
        return vo;
    }

    private Order requireUserOrder(Long userId, String orderNo) {
        Order order = orderMapper.selectOne(
                new LambdaQueryWrapper<Order>()
                        .eq(Order::getOrderNo, orderNo)
                        .eq(Order::getUserId, userId));
        if (order == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "订单不存在");
        }
        return order;
    }

    private int safePageNum(Integer pageNum) {
        return pageNum == null || pageNum < 1 ? 1 : pageNum;
    }

    private int safePageSize(Integer pageSize) {
        return pageSize == null || pageSize < 1 ? 10 : Math.min(pageSize, 100);
    }

    private record ResolvedItem(
            Long skuId,
            Long productId,
            Long categoryId,
            String productName,
            String productImage,
            String categoryName,
            String colorName,
            String sizeName,
            String skuCode,
            BigDecimal price,
            Integer quantity,
            BigDecimal subtotal,
            Integer stock,
            Long cartItemId) {
    }
}
