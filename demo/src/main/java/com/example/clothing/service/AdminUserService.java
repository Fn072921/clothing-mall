package com.example.clothing.service;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.dto.AdminUserQueryDTO;
import com.example.clothing.vo.UserVO;

public interface AdminUserService {

    PageResult<UserVO> page(AdminUserQueryDTO query);

    void updateStatus(Long id, Integer status);

    void resetPassword(Long id);
}
