package com.example.clothing.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.example.clothing.entity.ProductSku;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Update;

public interface ProductSkuMapper extends BaseMapper<ProductSku> {

    @Update("""
            UPDATE product_sku
            SET stock = stock - #{quantity}, sales = sales + #{quantity}
            WHERE id = #{skuId} AND stock >= #{quantity} AND status = 1
            """)
    int deductStock(@Param("skuId") Long skuId, @Param("quantity") Integer quantity);

    @Update("""
            UPDATE product_sku
            SET stock = stock + #{quantity}, sales = GREATEST(sales - #{quantity}, 0)
            WHERE id = #{skuId}
            """)
    int restoreStock(@Param("skuId") Long skuId, @Param("quantity") Integer quantity);
}
