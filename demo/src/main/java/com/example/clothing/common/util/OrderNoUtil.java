package com.example.clothing.common.util;

import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.concurrent.ThreadLocalRandom;

public final class OrderNoUtil {

    private static final DateTimeFormatter FORMATTER = DateTimeFormatter.ofPattern("yyyyMMddHHmmss");

    private OrderNoUtil() {
    }

    public static String generate(Long userId) {
        String time = LocalDateTime.now().format(FORMATTER);
        String userPart = String.format("%04d", userId == null ? 0 : userId % 10000);
        String randomPart = String.format("%04d", ThreadLocalRandom.current().nextInt(10000));
        return time + userPart + randomPart;
    }
}
