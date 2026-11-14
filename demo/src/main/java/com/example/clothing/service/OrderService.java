package com.example.clothing.service;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.dto.AdminOrderQueryDTO;
import com.example.clothing.dto.OrderCreateDTO;
import com.example.clothing.dto.OrderPreviewDTO;
import com.example.clothing.dto.OrderQueryDTO;
import com.example.clothing.dto.ShipDTO;
import com.example.clothing.vo.OrderDetailVO;
import com.example.clothing.vo.OrderListVO;
import com.example.clothing.vo.OrderPreviewVO;

public interface OrderService {

    OrderPreviewVO preview(Long userId, OrderPreviewDTO dto);

    String create(Long userId, OrderCreateDTO dto);

    PageResult<OrderListVO> userPage(Long userId, OrderQueryDTO query);

    OrderDetailVO userDetail(Long userId, String orderNo);

    PageResult<OrderListVO> adminPage(AdminOrderQueryDTO query);

    OrderDetailVO adminDetail(String orderNo);

    void adminShip(String orderNo, ShipDTO dto);

    void adminCancel(String orderNo);

    void pay(Long userId, String orderNo, Integer payType);

    void cancel(Long userId, String orderNo);

    void confirm(Long userId, String orderNo);
}
