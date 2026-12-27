package com.example.clothing.support;

import com.example.clothing.entity.Address;
import com.example.clothing.entity.Category;
import com.example.clothing.entity.Product;
import com.example.clothing.entity.ProductColor;
import com.example.clothing.entity.ProductSize;
import com.example.clothing.entity.ProductSku;
import com.example.clothing.entity.SysUser;
import com.example.clothing.mapper.AddressMapper;
import com.example.clothing.mapper.CategoryMapper;
import com.example.clothing.mapper.ProductColorMapper;
import com.example.clothing.mapper.ProductMapper;
import com.example.clothing.mapper.ProductSizeMapper;
import com.example.clothing.mapper.ProductSkuMapper;
import com.example.clothing.mapper.SysUserMapper;
import org.springframework.jdbc.core.JdbcTemplate;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

/**
 * 真库用例共用的建数据 / 清数据脚手架：按 tag 打标记，跑完按标记删，不留残留。
 * 只服务于需要真实 MySQL 的用例（*IT 与 @Tag("integration")）。
 */
public class MallFixture {

    public record Seeded(Long categoryId, Long productId, Long colorId, Long sizeId, Long skuId,
                         List<Long> userIds, List<Long> addressIds) {
    }

    private final CategoryMapper categoryMapper;
    private final ProductMapper productMapper;
    private final ProductColorMapper productColorMapper;
    private final ProductSizeMapper productSizeMapper;
    private final ProductSkuMapper productSkuMapper;
    private final SysUserMapper sysUserMapper;
    private final AddressMapper addressMapper;
    private final JdbcTemplate jdbc;

    public MallFixture(CategoryMapper categoryMapper, ProductMapper productMapper,
                       ProductColorMapper productColorMapper, ProductSizeMapper productSizeMapper,
                       ProductSkuMapper productSkuMapper, SysUserMapper sysUserMapper,
                       AddressMapper addressMapper, JdbcTemplate jdbc) {
        this.categoryMapper = categoryMapper;
        this.productMapper = productMapper;
        this.productColorMapper = productColorMapper;
        this.productSizeMapper = productSizeMapper;
        this.productSkuMapper = productSkuMapper;
        this.sysUserMapper = sysUserMapper;
        this.addressMapper = addressMapper;
        this.jdbc = jdbc;
    }

    /** 建一条"分类 → 商品 → 颜色/尺码 → SKU"链路，外加 userCount 个测试用户与各自的收货地址。 */
    public Seeded seed(String tag, int stock, int userCount) {
        purge(tag);

        Category category = new Category();
        category.setName(tag + "分类");
        category.setParentId(0L);
        category.setSort(999);
        category.setStatus(1);
        category.setIsDeleted(0);
        categoryMapper.insert(category);

        Product product = new Product();
        product.setCategoryId(category.getId());
        product.setName(tag + "商品");
        product.setSubtitle("库存用例专用");
        product.setMainImage("https://example.com/test.png");
        product.setMinPrice(new BigDecimal("129.00"));
        product.setMaxPrice(new BigDecimal("129.00"));
        product.setSales(0);
        product.setReviewCount(0);
        product.setStatus(1);
        product.setSort(999);
        product.setIsDeleted(0);
        productMapper.insert(product);

        ProductColor color = new ProductColor();
        color.setProductId(product.getId());
        color.setName(tag + "色");
        color.setSort(1);
        productColorMapper.insert(color);

        ProductSize size = new ProductSize();
        size.setProductId(product.getId());
        size.setName("M");
        size.setSort(1);
        productSizeMapper.insert(size);

        ProductSku sku = new ProductSku();
        sku.setProductId(product.getId());
        sku.setColorId(color.getId());
        sku.setSizeId(size.getId());
        sku.setSkuCode(tag + "-SKU");
        sku.setPrice(new BigDecimal("129.00"));
        sku.setStock(stock);
        sku.setSales(0);
        sku.setStatus(1);
        productSkuMapper.insert(sku);

        List<Long> userIds = new ArrayList<>();
        List<Long> addressIds = new ArrayList<>();
        for (int i = 0; i < userCount; i++) {
            SysUser user = new SysUser();
            user.setUsername(tag + "_user_" + i);
            user.setPassword("no-login-in-this-test");
            user.setNickname(tag + "用户" + i);
            user.setPhone(null);
            user.setRole("USER");
            user.setStatus(1);
            user.setIsDeleted(0);
            sysUserMapper.insert(user);
            userIds.add(user.getId());

            Address address = new Address();
            address.setUserId(user.getId());
            address.setReceiver(tag + "收件人");
            address.setPhone("13800000000");
            address.setProvince("广东省");
            address.setCity("广州市");
            address.setDistrict("海珠区");
            address.setDetail(tag + "地址 " + i);
            address.setIsDefault(1);
            addressMapper.insert(address);
            addressIds.add(address.getId());
        }

        return new Seeded(category.getId(), product.getId(), color.getId(), size.getId(),
                sku.getId(), userIds, addressIds);
    }

    /** 再挂一个同商品的 SKU，用来构造"一单多 SKU 且第二个扣不动"的场景。 */
    public Long addSku(String tag, Long productId, Long colorId, Long sizeId, int stock, int status) {
        ProductSku sku = new ProductSku();
        sku.setProductId(productId);
        sku.setColorId(colorId);
        sku.setSizeId(sizeId);
        sku.setSkuCode(tag + "-SKU2");
        sku.setPrice(new BigDecimal("59.00"));
        sku.setStock(stock);
        sku.setSales(0);
        sku.setStatus(status);
        productSkuMapper.insert(sku);
        return sku.getId();
    }

    public int stock(Long skuId) {
        Integer stock = jdbc.queryForObject("SELECT stock FROM product_sku WHERE id = ?", Integer.class, skuId);
        return stock == null ? -1 : stock;
    }

    public int sales(Long skuId) {
        Integer sales = jdbc.queryForObject("SELECT sales FROM product_sku WHERE id = ?", Integer.class, skuId);
        return sales == null ? -1 : sales;
    }

    public int count(String sql, Object... args) {
        Integer count = jdbc.queryForObject(sql, Integer.class, args);
        return count == null ? -1 : count;
    }

    public void renameProduct(Long productId, String name) {
        jdbc.update("UPDATE product SET name = ? WHERE id = ?", name, productId);
    }

    public void purge(String tag) {
        List<Long> userIds = jdbc.queryForList(
                // 下划线转义：LIKE 里 _ 是单字符通配，不转义会误删同名长度的真实账号
                "SELECT id FROM sys_user WHERE username LIKE ?", Long.class, tag + "\\_user\\_%");
        if (!userIds.isEmpty()) {
            String marks = placeholders(userIds.size());
            Object[] args = userIds.toArray();
            jdbc.update("DELETE FROM order_item WHERE order_no IN (SELECT order_no FROM orders WHERE user_id IN (" + marks + "))", args);
            jdbc.update("DELETE FROM orders WHERE user_id IN (" + marks + ")", args);
            jdbc.update("DELETE FROM cart_item WHERE user_id IN (" + marks + ")", args);
            jdbc.update("DELETE FROM address WHERE user_id IN (" + marks + ")", args);
            jdbc.update("DELETE FROM sys_user WHERE id IN (" + marks + ")", args);
        }

        List<Long> skuIds = jdbc.queryForList(
                "SELECT id FROM product_sku WHERE sku_code LIKE ?", Long.class, tag + "-SKU%");
        if (!skuIds.isEmpty()) {
            String marks = placeholders(skuIds.size());
            Object[] args = skuIds.toArray();
            jdbc.update("DELETE FROM order_item WHERE sku_id IN (" + marks + ")", args);
            jdbc.update("DELETE FROM product_sku WHERE id IN (" + marks + ")", args);
        }

        List<Long> productIds = jdbc.queryForList(
                // 带 % ：快照用例会把商品改名，只匹配原名会漏删
                "SELECT id FROM product WHERE name LIKE ?", Long.class, tag + "商品%");
        if (!productIds.isEmpty()) {
            String marks = placeholders(productIds.size());
            Object[] args = productIds.toArray();
            jdbc.update("DELETE FROM product_color WHERE product_id IN (" + marks + ")", args);
            jdbc.update("DELETE FROM product_size WHERE product_id IN (" + marks + ")", args);
            jdbc.update("DELETE FROM product WHERE id IN (" + marks + ")", args);
        }

        List<Long> categoryIds = jdbc.queryForList(
                "SELECT id FROM category WHERE name LIKE ?", Long.class, tag + "分类");
        if (!categoryIds.isEmpty()) {
            jdbc.update("DELETE FROM category WHERE id IN (" + placeholders(categoryIds.size()) + ")",
                    categoryIds.toArray());
        }
    }

    private String placeholders(int n) {
        return String.join(",", java.util.Collections.nCopies(n, "?"));
    }
}
