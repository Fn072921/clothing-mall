package com.example.clothing.controller.mall;

import com.example.clothing.common.result.Result;
import com.example.clothing.context.UserContext;
import com.example.clothing.dto.CartAddDTO;
import com.example.clothing.dto.CartCheckedBatchDTO;
import com.example.clothing.dto.CartUpdateDTO;
import com.example.clothing.service.CartService;
import com.example.clothing.vo.CartItemVO;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/cart")
@RequiredArgsConstructor
public class CartController {

    private final CartService cartService;

    @GetMapping
    public Result<List<CartItemVO>> list() {
        return Result.success(cartService.list(UserContext.getUserId()));
    }

    @PostMapping
    public Result<Void> add(@Valid @RequestBody CartAddDTO dto) {
        cartService.add(UserContext.getUserId(), dto);
        return Result.success();
    }

    @PutMapping("/{id}")
    public Result<Void> update(@PathVariable Long id, @Valid @RequestBody CartUpdateDTO dto) {
        cartService.update(UserContext.getUserId(), id, dto);
        return Result.success();
    }

    @PutMapping("/checked")
    public Result<Void> updateChecked(@Valid @RequestBody CartCheckedBatchDTO dto) {
        cartService.updateChecked(UserContext.getUserId(), dto);
        return Result.success();
    }

    @DeleteMapping("/{id}")
    public Result<Void> delete(@PathVariable Long id) {
        cartService.delete(UserContext.getUserId(), id);
        return Result.success();
    }

    @DeleteMapping
    public Result<Void> deleteBatch(@RequestParam("ids") List<Long> ids) {
        cartService.deleteBatch(UserContext.getUserId(), ids);
        return Result.success();
    }
}
