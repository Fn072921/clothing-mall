package com.example.clothing.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.update.LambdaUpdateWrapper;
import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.dto.AddressSaveDTO;
import com.example.clothing.entity.Address;
import com.example.clothing.mapper.AddressMapper;
import com.example.clothing.service.AddressService;
import com.example.clothing.vo.AddressVO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
public class AddressServiceImpl implements AddressService {

    private final AddressMapper addressMapper;

    @Override
    public List<AddressVO> list(Long userId) {
        return addressMapper.selectList(
                        new LambdaQueryWrapper<Address>()
                                .eq(Address::getUserId, userId)
                                .orderByDesc(Address::getIsDefault)
                                .orderByDesc(Address::getId))
                .stream()
                .map(AddressVO::from)
                .toList();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long create(Long userId, AddressSaveDTO dto) {
        Long count = addressMapper.selectCount(
                new LambdaQueryWrapper<Address>().eq(Address::getUserId, userId));
        int isDefault = (count == null || count == 0)
                ? 1
                : (dto.getIsDefault() == null ? 0 : dto.getIsDefault());
        if (isDefault == 1) {
            clearDefault(userId);
        }

        Address address = new Address();
        address.setUserId(userId);
        apply(address, dto);
        address.setIsDefault(isDefault);
        addressMapper.insert(address);
        return address.getId();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void update(Long userId, Long id, AddressSaveDTO dto) {
        Address address = requireOwned(userId, id);
        if (dto.getIsDefault() != null && dto.getIsDefault() == 1) {
            clearDefault(userId);
        }
        apply(address, dto);
        address.setIsDefault(dto.getIsDefault() == null ? address.getIsDefault() : dto.getIsDefault());
        addressMapper.updateById(address);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void delete(Long userId, Long id) {
        Address address = requireOwned(userId, id);
        boolean wasDefault = address.getIsDefault() != null && address.getIsDefault() == 1;
        addressMapper.deleteById(id);

        if (wasDefault) {
            List<Address> remaining = addressMapper.selectList(
                    new LambdaQueryWrapper<Address>()
                            .eq(Address::getUserId, userId)
                            .orderByDesc(Address::getId));
            if (!remaining.isEmpty()) {
                Address next = remaining.get(0);
                next.setIsDefault(1);
                addressMapper.updateById(next);
            }
        }
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void setDefault(Long userId, Long id) {
        Address address = requireOwned(userId, id);
        clearDefault(userId);
        address.setIsDefault(1);
        addressMapper.updateById(address);
    }

    private void apply(Address address, AddressSaveDTO dto) {
        address.setReceiver(dto.getReceiver().trim());
        address.setPhone(dto.getPhone().trim());
        address.setProvince(dto.getProvince());
        address.setCity(dto.getCity());
        address.setDistrict(dto.getDistrict());
        address.setDetail(dto.getDetail().trim());
    }

    private void clearDefault(Long userId) {
        addressMapper.update(null, new LambdaUpdateWrapper<Address>()
                .eq(Address::getUserId, userId)
                .set(Address::getIsDefault, 0));
    }

    private Address requireOwned(Long userId, Long id) {
        Address address = addressMapper.selectById(id);
        if (address == null || !userId.equals(address.getUserId())) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "收货地址不存在");
        }
        return address;
    }
}
