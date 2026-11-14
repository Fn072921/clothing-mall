package com.example.clothing.service;

import com.example.clothing.dto.LoginDTO;
import com.example.clothing.dto.PasswordUpdateDTO;
import com.example.clothing.dto.ProfileUpdateDTO;
import com.example.clothing.dto.RegisterDTO;
import com.example.clothing.vo.LoginVO;
import com.example.clothing.vo.UserVO;

public interface AuthService {

    void register(RegisterDTO dto);

    LoginVO login(LoginDTO dto, boolean adminOnly);

    UserVO currentUser();

    void updateProfile(ProfileUpdateDTO dto);

    void updatePassword(PasswordUpdateDTO dto);
}
