package com.example.clothing.service;

import com.example.clothing.dto.CategorySaveDTO;
import com.example.clothing.vo.CategoryTreeVO;

import java.util.List;

public interface CategoryService {

    List<CategoryTreeVO> tree(boolean onlyEnabled);

    Long create(CategorySaveDTO dto);

    void update(Long id, CategorySaveDTO dto);

    void delete(Long id);
}
