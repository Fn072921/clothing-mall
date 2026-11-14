package com.example.clothing.interceptor;

import com.example.clothing.common.result.Result;
import com.example.clothing.common.result.ResultCode;
import com.example.clothing.common.util.JwtUtil;
import com.example.clothing.context.LoginUser;
import com.example.clothing.context.UserContext;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.HandlerInterceptor;

import java.io.IOException;

@Component
@RequiredArgsConstructor
public class JwtAuthInterceptor implements HandlerInterceptor {

    private static final String BEARER_PREFIX = "Bearer ";

    private final JwtUtil jwtUtil;
    private final ObjectMapper objectMapper;

    @Override
    public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler)
            throws Exception {
        UserContext.clear();

        if ("OPTIONS".equalsIgnoreCase(request.getMethod())) {
            return true;
        }

        String uri = request.getRequestURI();
        String method = request.getMethod();
        if (isPublic(method, uri)) {
            return true;
        }

        String header = request.getHeader("Authorization");
        if (header == null || !header.startsWith(BEARER_PREFIX)) {
            writeError(response, ResultCode.UNAUTHORIZED);
            return false;
        }

        try {
            LoginUser user = jwtUtil.parseToken(header.substring(BEARER_PREFIX.length()));
            if (uri.startsWith("/api/admin") && !"ADMIN".equals(user.role())) {
                writeError(response, ResultCode.FORBIDDEN);
                return false;
            }
            UserContext.set(user);
            return true;
        } catch (Exception e) {
            writeError(response, ResultCode.UNAUTHORIZED);
            return false;
        }
    }

    @Override
    public void afterCompletion(HttpServletRequest request, HttpServletResponse response, Object handler, Exception ex) {
        UserContext.clear();
    }

    private boolean isPublic(String method, String uri) {
        if ("POST".equalsIgnoreCase(method)) {
            return "/api/auth/login".equals(uri)
                    || "/api/auth/register".equals(uri)
                    || "/api/admin/auth/login".equals(uri);
        }
        return "GET".equalsIgnoreCase(method)
                && (uri.startsWith("/api/products") || uri.startsWith("/api/categories"));
    }

    private void writeError(HttpServletResponse response, ResultCode resultCode) throws IOException {
        response.setStatus(resultCode.getHttpStatus());
        response.setCharacterEncoding("UTF-8");
        response.setContentType("application/json;charset=UTF-8");
        objectMapper.writeValue(response.getWriter(), Result.error(resultCode));
    }
}
