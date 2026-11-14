package com.example.clothing;

import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
@MapperScan("com.example.clothing.mapper")
public class ClothingMallApplication {

    public static void main(String[] args) {
        SpringApplication.run(ClothingMallApplication.class, args);
    }
}
