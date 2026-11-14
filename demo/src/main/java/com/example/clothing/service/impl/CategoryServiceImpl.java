package com.example.clothing.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.dto.CategorySaveDTO;
import com.example.clothing.entity.Category;
import com.example.clothing.entity.Product;
import com.example.clothing.mapper.CategoryMapper;
import com.example.clothing.mapper.ProductMapper;
import com.example.clothing.service.CategoryService;
import com.example.clothing.vo.CategoryTreeVO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.StringUtils;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
public class CategoryServiceImpl implements CategoryService {

    private final CategoryMapper categoryMapper;
    private final ProductMapper productMapper;

    @Override
    public List<CategoryTreeVO> tree(boolean onlyEnabled) {
        List<Category> categories = categoryMapper.selectList(
                new LambdaQueryWrapper<Category>()
                        .eq(onlyEnabled, Category::getStatus, 1)
                        .orderByAsc(Category::getParentId)
                        .orderByAsc(Category::getSort)
                        .orderByAsc(Category::getId));

        Map<Long, CategoryTreeVO> voById = new LinkedHashMap<>();
        for (Category category : categories) {
            voById.put(category.getId(), CategoryTreeVO.from(category));
        }

        List<CategoryTreeVO> roots = new ArrayList<>();
        for (Category category : categories) {
            CategoryTreeVO vo = voById.get(category.getId());
            if (category.getParentId() == null || category.getParentId() == 0L) {
                roots.add(vo);
            } else {
                CategoryTreeVO parent = voById.get(category.getParentId());
                if (parent != null) {
                    parent.getChildren().add(vo);
                }
            }
        }
        return roots;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long create(CategorySaveDTO dto) {
        validateParent(dto.getParentId());
        checkDuplicateName(dto.getName(), dto.getParentId(), null);

        Category category = new Category();
        category.setName(dto.getName().trim());
        category.setParentId(dto.getParentId());
        category.setSort(dto.getSort());
        category.setStatus(dto.getStatus());
        categoryMapper.insert(category);
        return category.getId();
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void update(Long id, CategorySaveDTO dto) {
        Category category = categoryMapper.selectById(id);
        if (category == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "分类不存在");
        }
        if (id.equals(dto.getParentId())) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "分类不能作为自己的父分类");
        }
        validateParent(dto.getParentId());

        Long childCount = categoryMapper.selectCount(
                new LambdaQueryWrapper<Category>().eq(Category::getParentId, id));
        if (childCount != null && childCount > 0 && dto.getParentId() != 0L) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "存在子分类，不能改为二级分类");
        }
        checkDuplicateName(dto.getName(), dto.getParentId(), id);

        category.setName(dto.getName().trim());
        category.setParentId(dto.getParentId());
        category.setSort(dto.getSort());
        category.setStatus(dto.getStatus());
        categoryMapper.updateById(category);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void delete(Long id) {
        Category category = categoryMapper.selectById(id);
        if (category == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "分类不存在");
        }

        Long childCount = categoryMapper.selectCount(
                new LambdaQueryWrapper<Category>().eq(Category::getParentId, id));
        if (childCount != null && childCount > 0) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "请先删除子分类");
        }

        Long productCount = productMapper.selectCount(
                new LambdaQueryWrapper<Product>().eq(Product::getCategoryId, id));
        if (productCount != null && productCount > 0) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "该分类下还有商品，不能删除");
        }

        categoryMapper.deleteById(id);
    }

    private void validateParent(Long parentId) {
        if (parentId == null || parentId == 0L) {
            return;
        }
        Category parent = categoryMapper.selectById(parentId);
        if (parent == null) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "父分类不存在");
        }
        if (parent.getParentId() != null && parent.getParentId() != 0L) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "只支持两级分类");
        }
    }

    private void checkDuplicateName(String name, Long parentId, Long excludeId) {
        if (!StringUtils.hasText(name)) {
            return;
        }
        Long count = categoryMapper.selectCount(
                new LambdaQueryWrapper<Category>()
                        .eq(Category::getName, name.trim())
                        .eq(Category::getParentId, parentId)
                        .ne(excludeId != null, Category::getId, excludeId));
        if (count != null && count > 0) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "同级分类名称已存在");
        }
    }
}
