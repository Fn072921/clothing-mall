package com.example.clothing.service;

import com.example.clothing.dto.AddressSaveDTO;
import com.example.clothing.vo.AddressVO;

import java.util.List;

public interface AddressService {

    List<AddressVO> list(Long userId);

    Long create(Long userId, AddressSaveDTO dto);

    void update(Long userId, Long id, AddressSaveDTO dto);

    void delete(Long userId, Long id);

    void setDefault(Long userId, Long id);
}
