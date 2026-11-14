package com.example.clothing.controller.admin;

import com.example.clothing.common.result.PageResult;
import com.example.clothing.common.result.Result;
import com.example.clothing.dto.AdminUserQueryDTO;
import com.example.clothing.dto.StatusUpdateDTO;
import com.example.clothing.service.AdminUserService;
import com.example.clothing.vo.UserVO;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/admin/users")
@RequiredArgsConstructor
public class AdminUserController {

    private final AdminUserService adminUserService;

    @GetMapping
    public Result<PageResult<UserVO>> list(@ModelAttribute AdminUserQueryDTO query) {
        return Result.success(adminUserService.page(query));
    }

    @PutMapping("/{id}/status")
    public Result<Void> updateStatus(@PathVariable Long id, @Valid @RequestBody StatusUpdateDTO dto) {
        adminUserService.updateStatus(id, dto.getStatus());
        return Result.success();
    }

    @PutMapping("/{id}/reset-password")
    public Result<Void> resetPassword(@PathVariable Long id) {
        adminUserService.resetPassword(id);
        return Result.success();
    }
}
