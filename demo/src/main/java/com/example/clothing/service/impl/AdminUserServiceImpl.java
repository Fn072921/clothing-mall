package com.example.clothing.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.context.UserContext;
import com.example.clothing.dto.AdminUserQueryDTO;
import com.example.clothing.entity.SysUser;
import com.example.clothing.mapper.SysUserMapper;
import com.example.clothing.service.AdminUserService;
import com.example.clothing.vo.UserVO;
import lombok.RequiredArgsConstructor;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.util.List;

@Service
@RequiredArgsConstructor
public class AdminUserServiceImpl implements AdminUserService {

    private final SysUserMapper sysUserMapper;
    private final PasswordEncoder passwordEncoder;

    @Override
    public PageResult<UserVO> page(AdminUserQueryDTO query) {
        Page<SysUser> page = new Page<>(safePageNum(query.getPageNum()), safePageSize(query.getPageSize()));
        LambdaQueryWrapper<SysUser> wrapper = new LambdaQueryWrapper<SysUser>()
                .orderByDesc(SysUser::getCreateTime)
                .orderByDesc(SysUser::getId);
        if (StringUtils.hasText(query.getKeyword())) {
            String keyword = query.getKeyword().trim();
            wrapper.and(w -> w.like(SysUser::getUsername, keyword)
                    .or().like(SysUser::getNickname, keyword)
                    .or().like(SysUser::getPhone, keyword));
        }
        if (StringUtils.hasText(query.getRole())) {
            wrapper.eq(SysUser::getRole, query.getRole());
        }
        if (query.getStatus() != null) {
            wrapper.eq(SysUser::getStatus, query.getStatus());
        }

        IPage<SysUser> result = sysUserMapper.selectPage(page, wrapper);
        List<UserVO> voList = result.getRecords().stream().map(UserVO::from).toList();
        return PageResult.of(voList, result.getTotal(), result.getCurrent(), result.getSize());
    }

    @Override
    public void updateStatus(Long id, Integer status) {
        if (status == null || (status != 0 && status != 1)) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "用户状态参数不正确");
        }
        SysUser user = requireUser(id);
        if (status == 0 && id.equals(UserContext.getUserId())) {
            throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "不能禁用当前登录账号");
        }
        if (status == 0 && "ADMIN".equals(user.getRole())) {
            Long activeAdmins = sysUserMapper.selectCount(
                    new LambdaQueryWrapper<SysUser>()
                            .eq(SysUser::getRole, "ADMIN")
                            .eq(SysUser::getStatus, 1));
            if (activeAdmins != null && activeAdmins <= 1) {
                throw new BusinessException(ResultCode.BAD_REQUEST.getCode(), "至少保留一个启用的管理员");
            }
        }

        user.setStatus(status);
        sysUserMapper.updateById(user);
    }

    @Override
    public void resetPassword(Long id) {
        SysUser user = requireUser(id);
        user.setPassword(passwordEncoder.encode("123456"));
        sysUserMapper.updateById(user);
    }

    private SysUser requireUser(Long id) {
        SysUser user = sysUserMapper.selectById(id);
        if (user == null) {
            throw new BusinessException(ResultCode.NOT_FOUND.getCode(), "用户不存在");
        }
        return user;
    }

    private int safePageNum(Integer pageNum) {
        return pageNum == null || pageNum < 1 ? 1 : pageNum;
    }

    private int safePageSize(Integer pageSize) {
        return pageSize == null || pageSize < 1 ? 10 : Math.min(pageSize, 100);
    }
}
