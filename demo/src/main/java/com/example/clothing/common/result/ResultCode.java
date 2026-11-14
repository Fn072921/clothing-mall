package com.example.clothing.common.result;

import lombok.Getter;

@Getter
public enum ResultCode {

    SUCCESS(200, "success"),
    BAD_REQUEST(400, "请求参数错误"),
    UNAUTHORIZED(401, "未登录或登录已过期"),
    FORBIDDEN(403, "无权限访问"),
    NOT_FOUND(404, "资源不存在"),
    BUSINESS_ERROR(4000, "业务处理失败"),
    STOCK_NOT_ENOUGH(4001, "库存不足"),
    ORDER_STATUS_ERROR(4002, "订单状态不允许该操作"),
    SYSTEM_ERROR(500, "系统异常");

    private final int code;
    private final String message;

    ResultCode(int code, String message) {
        this.code = code;
        this.message = message;
    }

    public int getHttpStatus() {
        return switch (code) {
            case 200 -> 200;
            case 401 -> 401;
            case 403 -> 403;
            case 404 -> 404;
            case 500 -> 500;
            default -> 400;
        };
    }
}
