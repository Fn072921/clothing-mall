package com.example.clothing.vo;

import com.example.clothing.entity.Address;
import lombok.Data;

@Data
public class AddressVO {

    private Long id;
    private String receiver;
    private String phone;
    private String province;
    private String city;
    private String district;
    private String detail;
    private Integer isDefault;
    private String fullAddress;

    public static AddressVO from(Address address) {
        AddressVO vo = new AddressVO();
        vo.setId(address.getId());
        vo.setReceiver(address.getReceiver());
        vo.setPhone(address.getPhone());
        vo.setProvince(address.getProvince());
        vo.setCity(address.getCity());
        vo.setDistrict(address.getDistrict());
        vo.setDetail(address.getDetail());
        vo.setIsDefault(address.getIsDefault());
        vo.setFullAddress(joinAddress(address));
        return vo;
    }

    public static String joinAddress(Address address) {
        StringBuilder builder = new StringBuilder();
        append(builder, address.getProvince());
        append(builder, address.getCity());
        append(builder, address.getDistrict());
        append(builder, address.getDetail());
        return builder.toString();
    }

    private static void append(StringBuilder builder, String value) {
        if (value != null && !value.isBlank()) {
            builder.append(value);
        }
    }
}
