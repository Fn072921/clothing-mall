package com.example.clothing.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.example.clothing.entity.Product;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Update;

public interface ProductMapper extends BaseMapper<Product> {

    @Update("UPDATE product SET sales = sales + #{quantity} WHERE id = #{productId}")
    int increaseSales(@Param("productId") Long productId, @Param("quantity") Integer quantity);

    @Update("UPDATE product SET sales = GREATEST(sales - #{quantity}, 0) WHERE id = #{productId}")
    int decreaseSales(@Param("productId") Long productId, @Param("quantity") Integer quantity);
}
