package com.example.clothing.entity;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableId;
import com.baomidou.mybatisplus.annotation.TableName;
import lombok.Data;

import java.time.LocalDateTime;

@Data
@TableName("product_size")
public class ProductSize {

    @TableId(type = IdType.AUTO)
    private Long id;

    private Long productId;
    private String name;
    private Integer sort;
    private LocalDateTime createTime;
}
