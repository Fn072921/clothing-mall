package com.example.clothing.service;

import com.example.clothing.dto.CartAddDTO;
import com.example.clothing.dto.CartCheckedBatchDTO;
import com.example.clothing.dto.CartUpdateDTO;
import com.example.clothing.vo.CartItemVO;

import java.util.List;

public interface CartService {

    List<CartItemVO> list(Long userId);

    void add(Long userId, CartAddDTO dto);

    void update(Long userId, Long id, CartUpdateDTO dto);

    void updateChecked(Long userId, CartCheckedBatchDTO dto);

    void delete(Long userId, Long id);

    void deleteBatch(Long userId, List<Long> ids);
}
