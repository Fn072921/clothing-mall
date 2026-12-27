package com.example.clothing;

import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.dto.OrderCreateDTO;
import com.example.clothing.dto.OrderItemRequest;
import com.example.clothing.mapper.AddressMapper;
import com.example.clothing.mapper.CategoryMapper;
import com.example.clothing.mapper.ProductColorMapper;
import com.example.clothing.mapper.ProductMapper;
import com.example.clothing.mapper.ProductSizeMapper;
import com.example.clothing.mapper.ProductSkuMapper;
import com.example.clothing.mapper.SysUserMapper;
import com.example.clothing.service.OrderService;
import com.example.clothing.support.MallFixture;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestInstance;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * 库存防超卖的并发实测：8 个用户对同一个 stock=5 的 SKU 同时下单。
 * 需要真实 MySQL，靠 *IT 命名排除在 mvn test 之外，单独跑：
 * mvn -f demo/pom.xml test -Dtest=StockOvertestConcurrencyIT
 * 用例本身不加 @Transactional——否则线程池里的事务边界会被外层测试事务改掉，测不到真实争抢。
 */
@SpringBootTest
@Tag("integration")
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class StockOvertestConcurrencyIT {

    private static final String TAG = "conc";
    private static final int STOCK = 5;
    private static final int THREADS = 8;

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
    void setUp() {
        fixture = new MallFixture(categoryMapper, productMapper, productColorMapper, productSizeMapper,
                productSkuMapper, sysUserMapper, addressMapper, jdbcTemplate);
        seeded = fixture.seed(TAG, STOCK, THREADS);
    }

    @AfterAll
    void tearDown() {
        fixture.purge(TAG);
    }

    @Test
    void oversellIsBlockedUnderConcurrentOrders() throws Exception {
        assertEquals(STOCK, fixture.stock(seeded.skuId()), "起点库存应为 " + STOCK);

        ExecutorService pool = Executors.newFixedThreadPool(THREADS);
        CountDownLatch startGate = new CountDownLatch(1);
        CountDownLatch doneGate = new CountDownLatch(THREADS);
        AtomicInteger success = new AtomicInteger();
        AtomicInteger stockShortage = new AtomicInteger();
        List<Throwable> unexpected = new ArrayList<>();

        for (int i = 0; i < THREADS; i++) {
            final long userId = seeded.userIds().get(i);
            final long addressId = seeded.addressIds().get(i);
            pool.submit(() -> {
                try {
                    startGate.await();
                    orderService.create(userId, orderDto(addressId));
                    success.incrementAndGet();
                } catch (BusinessException e) {
                    if (e.getCode() == 4001) {
                        stockShortage.incrementAndGet();
                    } else {
                        synchronized (unexpected) {
                            unexpected.add(e);
                        }
                    }
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    synchronized (unexpected) {
                        unexpected.add(e);
                    }
                } finally {
                    doneGate.countDown();
                }
            });
        }

        startGate.countDown();
        assertTrue(doneGate.await(60, TimeUnit.SECONDS), "并发下单未在 60s 内收尾");
        pool.shutdownNow();

        assertTrue(unexpected.isEmpty(), "出现非库存不足的异常: " + unexpected);
        assertEquals(STOCK, success.get(), "成功单数应等于库存数");
        assertEquals(THREADS - STOCK, stockShortage.get(), "多出的请求应全部被判库存不足");
        assertEquals(0, fixture.stock(seeded.skuId()), "库存不该被扣成负数");
        assertEquals(STOCK, fixture.count(
                "SELECT COUNT(1) FROM order_item WHERE sku_id = ?", seeded.skuId()), "订单明细应逐单写入");
        assertEquals(STOCK, fixture.sales(seeded.skuId()), "销量应只累加成功的那几单");
    }

    private OrderCreateDTO orderDto(long addressId) {
        OrderItemRequest item = new OrderItemRequest();
        item.setSkuId(seeded.skuId());
        item.setQuantity(1);

        OrderCreateDTO dto = new OrderCreateDTO();
        dto.setAddressId(addressId);
        dto.setItems(List.of(item));
        dto.setFromCart(false);
        dto.setRemark("并发防超卖实测");
        return dto;
    }
}
