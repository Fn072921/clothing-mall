package com.example.clothing.vo;

import com.example.clothing.entity.Category;
import lombok.Data;

import java.util.ArrayList;
import java.util.List;

@Data
public class CategoryTreeVO {

    private Long id;
    private String name;
    private Long parentId;
    private Integer sort;
    private Integer status;
    private List<CategoryTreeVO> children = new ArrayList<>();

    public static CategoryTreeVO from(Category category) {
        CategoryTreeVO vo = new CategoryTreeVO();
        vo.setId(category.getId());
        vo.setName(category.getName());
        vo.setParentId(category.getParentId());
        vo.setSort(category.getSort());
        vo.setStatus(category.getStatus());
        return vo;
    }
}
