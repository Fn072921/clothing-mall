package com.example.clothing.config;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.example.clothing.dto.OrderCreateDTO;
import com.example.clothing.dto.OrderItemRequest;
import com.example.clothing.dto.ShipDTO;
import com.example.clothing.entity.Address;
import com.example.clothing.entity.Order;
import com.example.clothing.entity.SysUser;
import com.example.clothing.mapper.AddressMapper;
import com.example.clothing.mapper.OrderMapper;
import com.example.clothing.mapper.SysUserMapper;
import com.example.clothing.service.OrderService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.util.List;

@Slf4j
@Component
@org.springframework.core.annotation.Order(2)
@RequiredArgsConstructor
public class DemoOrderInitializer implements CommandLineRunner {

    private final SysUserMapper sysUserMapper;
    private final AddressMapper addressMapper;
    private final OrderMapper orderMapper;
    private final OrderService orderService;

    @Value("${app.demo-data.enabled:true}")
    private boolean enabled;

    @Override
    public void run(String... args) {
        if (!enabled) {
            return;
        }
        Long orderCount = orderMapper.selectCount(null);
        if (orderCount != null && orderCount > 0) {
            return;
        }

        SysUser user = sysUserMapper.selectOne(
                new LambdaQueryWrapper<SysUser>().eq(SysUser::getUsername, "user"));
        if (user == null) {
            return;
        }

        Address address = addressMapper.selectOne(
                new LambdaQueryWrapper<Address>()
                        .eq(Address::getUserId, user.getId())
                        .orderByDesc(Address::getId)
                        .last("LIMIT 1"));
        if (address == null) {
            address = new Address();
            address.setUserId(user.getId());
            address.setReceiver("衣序演示用户");
            address.setPhone("13800138000");
            address.setProvince("浙江省");
            address.setCity("杭州市");
            address.setDistrict("西湖区");
            address.setDetail("文三路 1 号");
            address.setIsDefault(1);
            addressMapper.insert(address);
        }

        // skuId, quantity, daysAgo, status, payType
        int[][] specs = {
                {1, 1, 0, 1, 1},
                {7, 1, 1, 2, 2},
                {13, 1, 2, 3, 1},
                {19, 2, 3, 3, 2},
                {25, 1, 5, 1, 1},
                {31, 2, 7, 2, 2},
                {4, 1, 8, 3, 1},
                {10, 1, 10, 1, 2},
                {16, 1, 12, 2, 1},
                {22, 2, 14, 3, 2},
                {28, 1, 16, 4, 1},
                {34, 1, 18, 1, 2},
                {2, 1, 20, 2, 1},
                {8, 1, 22, 3, 2},
                {14, 1, 24, 1, 1},
                {20, 2, 26, 2, 2},
                {26, 1, 28, 3, 1},
                {32, 1, 29, 0, 1},
        };

        int created = 0;
        for (int i = 0; i < specs.length; i++) {
            int[] spec = specs[i];
            try {
                OrderCreateDTO dto = new OrderCreateDTO();
                dto.setAddressId(address.getId());
                dto.setFromCart(false);
                OrderItemRequest item = new OrderItemRequest();
                item.setSkuId((long) spec[0]);
                item.setQuantity(spec[1]);
                dto.setItems(List.of(item));
                dto.setRemark("衣序演示订单");

                String orderNo = orderService.create(user.getId(), dto);
                int status = spec[3];
                if (status == 4) {
                    orderService.cancel(user.getId(), orderNo);
                } else {
                    if (status >= 1) {
                        orderService.pay(user.getId(), orderNo, spec[4]);
                    }
                    if (status >= 2) {
                        ShipDTO ship = new ShipDTO();
                        ship.setLogisticsCompany("顺丰速运");
                        ship.setLogisticsNo("SFDEMO" + String.format("%06d", i + 1));
                        orderService.adminShip(orderNo, ship);
                    }
                    if (status >= 3) {
                        orderService.confirm(user.getId(), orderNo);
                    }
                }

                LocalDateTime base = LocalDateTime.now()
                        .minusDays(spec[2])
                        .withHour(10 + (i % 8))
                        .withMinute((i * 7) % 60)
                        .withSecond(0)
                        .withNano(0);
                LambdaUpdateWrapper<Order> update = new LambdaUpdateWrapper<Order>()
                        .eq(Order::getOrderNo, orderNo)
                        .set(Order::getCreateTime, base);
                if (status >= 1) {
                    update.set(Order::getPayTime, base.plusMinutes(8));
                }
                if (status >= 2) {
                    update.set(Order::getShipTime, base.plusDays(1).plusHours(2));
                }
                if (status >= 3) {
                    update.set(Order::getFinishTime, base.plusDays(3));
                }
                if (status == 4) {
                    update.set(Order::getCancelTime, base.plusHours(1));
                }
                orderMapper.update(null, update);
                created++;
            } catch (Exception e) {
                log.warn("Failed to seed demo order {}", i, e);
            }
        }
        log.info("Seeded {} demo orders for user {}", created, user.getUsername());
    }
}
