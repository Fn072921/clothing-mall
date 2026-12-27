package com.example.clothing.web;

import com.example.clothing.common.exception.BusinessException;
import com.example.clothing.common.exception.GlobalExceptionHandler;
import com.example.clothing.common.result.Result;
import com.example.clothing.controller.mall.OrderController;
import com.example.clothing.service.OrderService;
import jakarta.validation.ConstraintViolationException;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MaxUploadSizeExceededException;
import org.springframework.web.servlet.resource.NoResourceFoundException;

import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * 接口契约层：GlobalExceptionHandler 的 8 个分支逐个对齐一条，
 * 断状态码二次映射、中文文案、错误体形状一致且不外泄堆栈。
 * 用 standaloneSetup 而非 @WebMvcTest——绕开 JwtAuthInterceptor 与 MyBatis，不需要数据库，CI 里也能跑。
 */
class GlobalExceptionHandlerContractTest {

    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders
                .standaloneSetup(new ProbeController(), new OrderController(Mockito.mock(OrderService.class)))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @RestController
    @RequestMapping("/probe")
    static class ProbeController {

        @GetMapping("/business")
        Result<Void> business(@RequestParam int code) {
            throw new BusinessException(code, "业务文案 " + code);
        }

        @GetMapping("/duplicate")
        Result<Void> duplicate() {
            throw new DuplicateKeyException("Duplicate entry 'alice' for key 'username_UNIQUE'");
        }

        @GetMapping("/upload")
        Result<Void> upload() {
            throw new MaxUploadSizeExceededException(5L * 1024 * 1024);
        }

        @GetMapping("/missing")
        Result<Void> missing() throws NoResourceFoundException {
            throw new NoResourceFoundException(HttpMethod.GET, "api/not-here");
        }

        @GetMapping("/constraint")
        Result<Void> constraint(@RequestParam(defaultValue = "1") int empty) {
            if (empty == 1) {
                throw new ConstraintViolationException("没有明细", Set.of());
            }
            jakarta.validation.ConstraintViolation<?> violation = Mockito.mock(jakarta.validation.ConstraintViolation.class);
            Mockito.when(violation.getMessage()).thenReturn("购买数量不正确");
            throw new ConstraintViolationException(Set.of(violation));
        }

        @GetMapping("/boom")
        Result<Void> boom() {
            throw new IllegalStateException("jdbc:mysql://root:123456@localhost 这类内部信息");
        }

        @PostMapping("/bind")
        Result<Void> bind(@Valid @ModelAttribute ProbeQuery query) {
            return Result.success();
        }
    }

    static class ProbeQuery {

        @Min(value = 1, message = "页码至少为 1")
        private Integer pageNum;

        public Integer getPageNum() {
            return pageNum;
        }

        public void setPageNum(Integer pageNum) {
            this.pageNum = pageNum;
        }
    }

    private String bodyOf(MvcResult result) throws Exception {
        return result.getResponse().getContentAsString();
    }

    @Test
    void businessCode4001KeepsItsOwnCodeAndReturnsHttp400() throws Exception {
        mvc.perform(get("/probe/business").param("code", "4001"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(4001))
                .andExpect(jsonPath("$.message").value("业务文案 4001"));
    }

    @Test
    void businessCodesMapToRealHttpStatus() throws Exception {
        mvc.perform(get("/probe/business").param("code", "401")).andExpect(status().isUnauthorized());
        mvc.perform(get("/probe/business").param("code", "403")).andExpect(status().isForbidden());
        mvc.perform(get("/probe/business").param("code", "404")).andExpect(status().isNotFound());
        mvc.perform(get("/probe/business").param("code", "500")).andExpect(status().isInternalServerError());
        mvc.perform(get("/probe/business").param("code", "4000")).andExpect(status().isBadRequest());
    }

    @Test
    void duplicateKeyBecomesChineseTextWithoutDriverMessage() throws Exception {
        MvcResult result = mvc.perform(get("/probe/duplicate"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(400))
                .andExpect(jsonPath("$.message").value("数据已存在，请勿重复提交"))
                .andReturn();
        assertFalse(bodyOf(result).contains("Duplicate entry"), "驱动原文不应回给客户端");
    }

    @Test
    void uploadSizeLimitUsesChineseMessage() throws Exception {
        mvc.perform(get("/probe/upload"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("上传文件不能超过 5MB"));
    }

    @Test
    void missingResourceReturns404WithChineseText() throws Exception {
        mvc.perform(get("/probe/missing"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.code").value(404))
                .andExpect(jsonPath("$.message").value("资源不存在"));
    }

    @Test
    void constraintViolationUsesFirstViolationMessage() throws Exception {
        mvc.perform(get("/probe/constraint").param("empty", "0"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("购买数量不正确"));
    }

    @Test
    void constraintViolationWithoutDetailsFallsBackToGenericText() throws Exception {
        mvc.perform(get("/probe/constraint").param("empty", "1"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(400))
                .andExpect(jsonPath("$.message").value("请求参数错误"));
    }

    @Test
    void unexpectedErrorHidesTypeAndDetail() throws Exception {
        MvcResult result = mvc.perform(get("/probe/boom"))
                .andExpect(status().isInternalServerError())
                .andExpect(jsonPath("$.code").value(500))
                .andExpect(jsonPath("$.message").value("系统异常，请稍后重试"))
                .andReturn();
        String body = bodyOf(result);
        assertFalse(body.contains("IllegalStateException"), "异常类名不应出现在响应体");
        assertFalse(body.contains("123456"), "异常文案里的内部信息不应透传");
        assertFalse(body.contains("at com."), "堆栈不应出现在响应体");
    }

    @Test
    void quantityOverLimitUsesAnnotationMessageOnRealController() throws Exception {
        mvc.perform(post("/api/orders")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"addressId\":1,\"items\":[{\"skuId\":1,\"quantity\":100}]}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(400))
                .andExpect(jsonPath("$.message").value("购买数量不能超过 99"));
    }

    @Test
    void missingAddressIdUsesAnnotationMessage() throws Exception {
        mvc.perform(post("/api/orders")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"items\":[{\"skuId\":1,\"quantity\":1}]}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("请选择收货地址"));
    }

    @Test
    void emptyOrderItemsPassesBeanValidationSoOnlyServiceCanGuardIt() throws Exception {
        // OrderPreviewDTO.items 没有 @NotEmpty：空清单在契约层放行，靠 OrderServiceImpl:385-395 抛 400
        mvc.perform(post("/api/orders")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"addressId\":1,\"items\":[]}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(200));
    }

    @Test
    void queryObjectBindFailureIsBadRequestWithChineseText() throws Exception {
        mvc.perform(post("/probe/bind").param("pageNum", "0"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.message").value("页码至少为 1"));
    }

    @Test
    void everyErrorBodyHasTheSameThreeKeys() throws Exception {
        for (String path : new String[]{"/probe/duplicate", "/probe/upload", "/probe/missing", "/probe/constraint", "/probe/boom"}) {
            MvcResult result = mvc.perform(get(path)).andReturn();
            String body = bodyOf(result);
            assertTrue(body.contains("\"code\""), path + " 缺 code");
            assertTrue(body.contains("\"message\""), path + " 缺 message");
            assertTrue(body.contains("\"data\""), path + " 缺 data");
            assertFalse(body.contains("\"trace\"") || body.contains("\"stackTrace\""), path + " 泄露堆栈字段");
        }
    }
}
