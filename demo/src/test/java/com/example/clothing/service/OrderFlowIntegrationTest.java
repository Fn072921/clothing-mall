package com.example.clothing.service;

import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.dto.OrderCreateDTO;
import com.example.clothing.dto.OrderItemRequest;
import com.example.clothing.common.enums.OrderStatus;
import com.example.clothing.mapper.AddressMapper;
import com.example.clothing.mapper.CategoryMapper;
import com.example.clothing.mapper.ProductColorMapper;
import com.example.clothing.mapper.ProductMapper;
import com.example.clothing.mapper.ProductSizeMapper;
import com.example.clothing.mapper.ProductSkuMapper;
import com.example.clothing.mapper.SysUserMapper;
import com.example.clothing.support.MallFixture;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestInstance;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;

/**
 * 真库事务层：下单 / 支付 / 取消的状态条件、库存回补与订单明细快照。
 * 打 @Tag("integration")，默认 mvn test 不执行（surefire excludedGroups）；
 * 单独跑：mvn -f demo/pom.xml test -Dtest=OrderFlowIntegrationTest -DexcludedGroups=
 * 不加 @Transactional：加了服务层的事务会被外层测试事务吞掉，断不到"整单回滚"。
 */
@SpringBootTest
@Tag("integration")
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class OrderFlowIntegrationTest {

    private static final String TAG = "l2";

    @Autowired
    private OrderService orderService;
    @Autowired
    private CategoryMapper categoryMapper;
    @Autowired
    private ProductMapper productMapper;
    @Autowired
    private ProductColorMapper productColorMapper;
    @Autowired
    private ProductSizeMapper productSizeMapper;
    @Autowired
    private ProductSkuMapper productSkuMapper;
    @Autowired
    private AddressMapper addressMapper;
    @Autowired
    private SysUserMapper sysUserMapper;
    @Autowired
    private JdbcTemplate jdbcTemplate;

    private MallFixture fixture;
    private MallFixture.Seeded seeded;

    @BeforeAll
    void setUpClass() {
        fixture = new MallFixture(categoryMapper, productMapper, productColorMapper, productSizeMapper,
                productSkuMapper, sysUserMapper, addressMapper, jdbcTemplate);
    }

    @AfterAll
    void tearDownClass() {
        fixture.purge(TAG);
    }

    @BeforeEach
    void seedStack() {
        seeded = fixture.seed(TAG, 5, 2);
    }

    @AfterEach
    void cleanStack() {
        fixture.purge(TAG);
    }

    @Test
    void insufficientStockRejectsOrderAndLeavesStockUntouched() {
        BusinessException error = assertThrows(BusinessException.class,
                () -> orderService.create(seeded.userIds().get(0), dto(seeded.addressIds().get(0), seeded.skuId(), 6)));

        assertEquals(ResultCode.STOCK_NOT_ENOUGH.getCode(), error.getCode());
        assertEquals(5, fixture.stock(seeded.skuId()));
        assertEquals(0, orderCountOf(seeded.userIds().get(0)));
    }

    @Test
    void otherUsersAddressCannotBeUsed() {
        long ownerA = seeded.userIds().get(0);
        long addressOfB = seeded.addressIds().get(1);

        BusinessException error = assertThrows(BusinessException.class,
                () -> orderService.create(ownerA, dto(addressOfB, seeded.skuId(), 1)));

        assertEquals(ResultCode.NOT_FOUND.getCode(), error.getCode());
        assertEquals(0, orderCountOf(ownerA));
        assertEquals(5, fixture.stock(seeded.skuId()), "校验失败不该动库存");
    }

    @Test
    void orderItemSnapshotsProductFactsEvenAfterProductChanges() {
        long user = seeded.userIds().get(0);
        String orderNo = orderService.create(user, dto(seeded.addressIds().get(0), seeded.skuId(), 2));

        fixture.renameProduct(seeded.productId(), TAG + "商品已改名");

        Map<String, Object> item = jdbcTemplate.queryForMap(
                "SELECT product_name, product_image, category_name, color_name, size_name, sku_code, price, quantity, subtotal"
                        + " FROM order_item WHERE order_no = ?", orderNo);
        assertEquals(TAG + "商品", item.get("product_name"), "改名后历史订单仍应显示下单时的商品名");
        assertEquals(2, ((Number) item.get("quantity")).intValue());
        for (String field : List.of("product_image", "category_name", "color_name", "size_name", "sku_code")) {
            assertNotNull(item.get(field), "快照字段 " + field + " 不应为空");
        }
        assertEquals(3, fixture.stock(seeded.skuId()), "下单扣减 2 件");
        assertEquals(2, fixture.sales(seeded.skuId()), "SKU 销量随扣减累加");
    }

    @Test
    void cancelPendingOrderRestoresStockAndKeepsSalesNonNegative() {
        long user = seeded.userIds().get(0);
        String orderNo = orderService.create(user, dto(seeded.addressIds().get(0), seeded.skuId(), 4));
        assertEquals(1, fixture.stock(seeded.skuId()));

        orderService.cancel(user, orderNo);

        assertEquals(5, fixture.stock(seeded.skuId()), "取消应把 4 件全部回补");
        assertEquals(0, fixture.sales(seeded.skuId()), "销量回补不得变成负数");
        assertEquals(OrderStatus.CANCELLED.getCode(), statusOf(orderNo));
    }

    @Test
    void payingTwiceIsBlockedByTheStateCondition() {
        long user = seeded.userIds().get(0);
        String orderNo = orderService.create(user, dto(seeded.addressIds().get(0), seeded.skuId(), 1));

        orderService.pay(user, orderNo, 1);
        Object firstPayTime = payTimeOf(orderNo);
        assertEquals(OrderStatus.PENDING_SHIPMENT.getCode(), statusOf(orderNo));

        BusinessException error = assertThrows(BusinessException.class, () -> orderService.pay(user, orderNo, 2));
        assertEquals(ResultCode.ORDER_STATUS_ERROR.getCode(), error.getCode());
        assertEquals(OrderStatus.PENDING_SHIPMENT.getCode(), statusOf(orderNo));
        assertEquals(firstPayTime, payTimeOf(orderNo), "重复支付不该改写支付时间");
        assertEquals(1, payTypeOf(orderNo), "重复支付不该改写支付方式");
    }

    private int statusOf(String orderNo) {
        return jdbcTemplate.queryForObject("SELECT status FROM orders WHERE order_no = ?", Integer.class, orderNo);
    }

    private Object payTimeOf(String orderNo) {
        return jdbcTemplate.queryForObject("SELECT pay_time FROM orders WHERE order_no = ?", Object.class, orderNo);
    }

    private int payTypeOf(String orderNo) {
        return jdbcTemplate.queryForObject("SELECT pay_type FROM orders WHERE order_no = ?", Integer.class, orderNo);
    }

    private int orderCountOf(long userId) {
        return fixture.count("SELECT COUNT(1) FROM orders WHERE user_id = ?", userId);
    }

    private OrderCreateDTO dto(long addressId, long skuId, int quantity) {
        OrderItemRequest item = new OrderItemRequest();
        item.setSkuId(skuId);
        item.setQuantity(quantity);

        OrderCreateDTO dto = new OrderCreateDTO();
        dto.setAddressId(addressId);
        dto.setItems(List.of(item));
        dto.setFromCart(false);
        dto.setRemark("真库用例");
        return dto;
    }
}
