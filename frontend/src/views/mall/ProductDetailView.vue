<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getProduct } from '@/api/product'
import { getToken } from '@/utils/auth'
import { colorHex, formatPriceRange } from '@/utils/format'
import { useCartStore } from '@/stores/cart'

const route = useRoute()
const router = useRouter()
const cartStore = useCartStore()

const product = ref(null)
const loading = ref(false)
const selectedColorId = ref(null)
const selectedSizeId = ref(null)
const quantity = ref(1)
const activeTab = ref('detail')

const colors = computed(() => product.value?.colors || [])
const sizes = computed(() => product.value?.sizes || [])
const skus = computed(() => product.value?.skus || [])
const selectedColor = computed(
  () => colors.value.find((color) => color.id === selectedColorId.value) || null,
)
const selectedSku = computed(
  () =>
    skus.value.find(
      (sku) => sku.colorId === selectedColorId.value && sku.sizeId === selectedSizeId.value,
    ) || null,
)
const displayImage = computed(
  () => selectedColor.value?.image || product.value?.mainImage || '/images/seed/p1.svg',
)
const priceText = computed(() => {
  if (selectedSku.value) {
    return Number(selectedSku.value.price).toFixed(2)
  }
  if (!product.value) {
    return ''
  }
  return formatPriceRange(product.value.minPrice, product.value.maxPrice)
})
const stock = computed(() => selectedSku.value?.stock ?? 0)
const canBuy = computed(
  () => Boolean(selectedSku.value && selectedSku.value.status === 1 && stock.value > 0),
)
const selectedColorName = computed(() => selectedColor.value?.name || '请选择')
const sizeAvailability = computed(() => {
  const availability = new Map()
  for (const size of sizes.value) {
    const sku = skus.value.find(
      (item) => item.colorId === selectedColorId.value && item.sizeId === size.id,
    )
    availability.set(size.id, Boolean(sku && sku.status === 1 && sku.stock > 0))
  }
  return availability
})

async function fetchDetail() {
  loading.value = true
  try {
    const data = await getProduct(route.params.id)
    product.value = data
    const firstColor = data.colors?.[0]
    selectedColorId.value = firstColor?.id ?? null
    const firstAvailable = data.skus?.find(
      (sku) => sku.colorId === firstColor?.id && sku.status === 1 && sku.stock > 0,
    )
    selectedSizeId.value = firstAvailable?.sizeId ?? data.sizes?.[0]?.id ?? null
  } catch {
    product.value = null
  } finally {
    loading.value = false
  }
}

watch(() => route.params.id, fetchDetail, { immediate: true })

function selectColor(id) {
  selectedColorId.value = id
  if (!sizeAvailability.value.get(selectedSizeId.value)) {
    const available = skus.value.find(
      (sku) => sku.colorId === id && sku.status === 1 && sku.stock > 0,
    )
    if (available) {
      selectedSizeId.value = available.sizeId
    }
  }
}

function selectSize(size) {
  if (!sizeAvailability.value.get(size.id)) {
    return
  }
  selectedSizeId.value = size.id
}

function requireLogin() {
  if (!getToken()) {
    ElMessage.warning('请先登录')
    router.push({ path: '/login', query: { redirect: route.fullPath } })
    return false
  }
  return true
}

async function addToCart() {
  if (!requireLogin()) {
    return
  }
  if (!selectedSku.value) {
    ElMessage.warning('请先选择颜色和尺码')
    return
  }
  if (!canBuy.value) {
    ElMessage.warning('该规格暂时缺货')
    return
  }
  try {
    await cartStore.add(selectedSku.value.id, quantity.value)
    ElMessage.success('已加入购物车')
  } catch {
    // The request interceptor displays the error message.
  }
}

function buyNow() {
  if (!requireLogin()) {
    return
  }
  if (!selectedSku.value) {
    ElMessage.warning('请先选择颜色和尺码')
    return
  }
  if (!canBuy.value) {
    ElMessage.warning('该规格暂时缺货')
    return
  }
  router.push({
    path: '/checkout',
    query: { skuId: selectedSku.value.id, quantity: quantity.value },
  })
}
</script>

<template>
  <section class="container detail-page" v-loading="loading">
    <nav class="breadcrumb" aria-label="面包屑">
      <router-link to="/">首页</router-link>
      <span>/</span>
      <router-link to="/products">全部商品</router-link>
      <span>/</span>
      <span>{{ product?.name || '商品详情' }}</span>
    </nav>

    <div v-if="product" class="detail-grid">
      <div class="gallery">
        <div class="main-image">
          <img :src="displayImage" :alt="product.name" />
          <span v-if="product.sales > 0" class="image-badge">热卖</span>
        </div>
        <div class="gallery-notes">
          <div>
            <span>面料</span>
            <strong>精梳棉 / 混纺</strong>
          </div>
          <div>
            <span>版型</span>
            <strong>宽松 / 直筒</strong>
          </div>
          <div>
            <span>洗涤</span>
            <strong>冷水轻柔洗</strong>
          </div>
        </div>
      </div>

      <div class="detail-info">
        <p class="kicker">{{ product.categoryName }}</p>
        <h1>{{ product.name }}</h1>
        <p class="detail-subtitle">{{ product.subtitle }}</p>

        <div class="detail-price-row">
          <span class="detail-price price">¥ {{ priceText }}</span>
          <span class="detail-rating">
            {{ Number(product.avgRating || 5).toFixed(1) }} 分 · 已售 {{ product.sales || 0 }} 件
          </span>
        </div>

        <p class="detail-lede">
          选一件能反复穿的单品。面料舒服、版型利落，搭牛仔裤、半身裙或外套都不会出错。
        </p>

        <div class="option-group">
          <div class="option-label">
            <span>颜色</span>
            <span class="option-value">{{ selectedColorName }}</span>
          </div>
          <div class="color-options">
            <button
              v-for="color in colors"
              :key="color.id"
              type="button"
              class="color-option"
              :class="{ active: selectedColorId === color.id }"
              :style="{ backgroundColor: colorHex(color.name) }"
              :aria-label="color.name"
              :title="color.name"
              @click="selectColor(color.id)"
            ></button>
          </div>
        </div>

        <div class="option-group">
          <div class="option-label">
            <span>尺码</span>
            <span class="option-value">
              {{ sizes.find((size) => size.id === selectedSizeId)?.name || '请选择' }}
            </span>
          </div>
          <div class="size-options">
            <button
              v-for="size in sizes"
              :key="size.id"
              type="button"
              class="size-option"
              :class="{ active: selectedSizeId === size.id }"
              :disabled="!sizeAvailability.get(size.id)"
              @click="selectSize(size)"
            >
              {{ size.name }}
            </button>
          </div>
        </div>

        <div class="option-group quantity-group">
          <div class="option-label">
            <span>数量</span>
          </div>
          <el-input-number v-model="quantity" :min="1" :max="Math.max(stock, 1)" size="default" />
        </div>

        <p class="stock-note">
          {{ selectedSku ? `该规格库存 ${stock} 件` : '请选择颜色和尺码' }}
        </p>

        <div class="detail-actions">
          <el-button type="primary" size="large" :disabled="!canBuy" @click="addToCart">
            加入购物车
          </el-button>
          <el-button size="large" :disabled="!canBuy" @click="buyNow">立即购买</el-button>
        </div>

        <div class="service-notes">
          <span>满 99 元包邮</span>
          <span>7 天无理由退换</span>
          <span>正品保障</span>
        </div>
      </div>
    </div>

    <div v-else-if="!loading" class="detail-empty">
      <p class="empty-mark">没有找到这件商品</p>
      <p>它可能已经下架，去看看其他单品吧。</p>
      <el-button @click="router.push('/products')">浏览全部商品</el-button>
    </div>

    <div v-if="product" class="detail-tabs">
      <div class="tab-head" role="tablist">
        <button
          type="button"
          class="tab-button"
          :class="{ active: activeTab === 'detail' }"
          role="tab"
          :aria-selected="activeTab === 'detail'"
          @click="activeTab = 'detail'"
        >
          商品详情
        </button>
        <button
          type="button"
          class="tab-button"
          :class="{ active: activeTab === 'reviews' }"
          role="tab"
          :aria-selected="activeTab === 'reviews'"
          @click="activeTab = 'reviews'"
        >
          商品评价
        </button>
      </div>

      <div v-if="activeTab === 'detail'" class="tab-panel">
        <div class="detail-copy" v-html="product.detail || '<p>暂无商品详情。</p>'"></div>
        <div class="spec-grid">
          <div>
            <span>商品品类</span>
            <strong>{{ product.categoryName }}</strong>
          </div>
          <div>
            <span>可选颜色</span>
            <strong>{{ colors.map((color) => color.name).join(' / ') }}</strong>
          </div>
          <div>
            <span>可选尺码</span>
            <strong>{{ sizes.map((size) => size.name).join(' / ') }}</strong>
          </div>
          <div>
            <span>发货说明</span>
            <strong>48 小时内发出</strong>
          </div>
        </div>
      </div>

      <div v-else class="tab-panel">
        <div class="review-empty">
          <p class="empty-mark">还没有评价</p>
          <p>收到商品并确认收货后，就可以留下你的穿着感受。</p>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.detail-page {
  padding: 30px 0 20px;
}

.breadcrumb {
  display: flex;
  gap: 8px;
  padding-bottom: 22px;
  border-bottom: 1px solid var(--line);
  color: var(--ink-soft);
  font-size: 11px;
}

.breadcrumb a:hover {
  color: var(--ink);
}

.detail-grid {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 58px;
  padding-top: 40px;
}

.gallery {
  position: sticky;
  top: 112px;
  align-self: start;
}

.main-image {
  position: relative;
  overflow: hidden;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.main-image img {
  width: 100%;
  aspect-ratio: 4 / 5;
  object-fit: cover;
}

.image-badge {
  position: absolute;
  top: 16px;
  left: 16px;
  padding: 4px 9px;
  border: 1px dashed rgba(32, 36, 31, 0.28);
  background: rgba(255, 252, 246, 0.9);
  font-size: 11px;
  letter-spacing: 0.1em;
}

.gallery-notes {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  margin-top: 18px;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.gallery-notes div {
  padding: 14px 12px;
  border-right: 1px solid var(--line);
}

.gallery-notes div:last-child {
  border-right: 0;
}

.gallery-notes span {
  display: block;
  margin-bottom: 5px;
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.1em;
}

.gallery-notes strong {
  font-size: 11px;
  font-weight: 500;
}

.detail-info {
  padding-top: 8px;
}

.detail-info h1 {
  font-size: clamp(36px, 4.4vw, 54px);
}

.detail-subtitle {
  margin: 12px 0 0;
  color: var(--ink-soft);
  font-size: 14px;
}

.detail-price-row {
  display: flex;
  align-items: baseline;
  gap: 18px;
  margin-top: 26px;
  padding-bottom: 22px;
  border-bottom: 1px solid var(--line);
}

.detail-price {
  font-family: var(--font-serif);
  font-size: 30px;
}

.detail-rating {
  color: var(--ink-soft);
  font-size: 11px;
}

.detail-lede {
  max-width: 460px;
  margin: 22px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.9;
}

.option-group {
  margin-top: 26px;
}

.option-label {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 10px;
  font-size: 12px;
}

.option-value {
  color: var(--ink-soft);
}

.color-options {
  display: flex;
  gap: 10px;
}

.color-option {
  width: 34px;
  height: 34px;
  padding: 0;
  border: 1px solid var(--line);
  border-radius: 50%;
  cursor: pointer;
  transition:
    box-shadow 200ms ease,
    transform 200ms ease;
}

.color-option:hover {
  transform: translateY(-1px);
}

.color-option.active {
  box-shadow:
    0 0 0 2px var(--paper),
    0 0 0 3px var(--forest);
}

.size-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.size-option {
  min-width: 46px;
  height: 38px;
  padding: 0 14px;
  border: 1px solid var(--line);
  background: transparent;
  color: var(--ink);
  font-size: 12px;
  cursor: pointer;
  transition:
    border-color 200ms ease,
    background-color 200ms ease,
    color 200ms ease;
}

.size-option:hover:not(:disabled) {
  border-color: var(--ink);
}

.size-option.active {
  border-color: var(--forest);
  background: var(--forest);
  color: var(--paper);
}

.size-option:disabled {
  cursor: not-allowed;
  opacity: 0.32;
}

.quantity-group {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
}

.quantity-group .option-label {
  margin-bottom: 0;
}

.stock-note {
  margin: 14px 0 0;
  color: var(--ink-soft);
  font-size: 11px;
}

.detail-actions {
  display: flex;
  gap: 12px;
  margin-top: 22px;
}

.detail-actions :deep(.el-button) {
  flex: 1;
  height: 46px;
}

.service-notes {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
  color: var(--ink-soft);
  font-size: 11px;
}

.detail-tabs {
  margin-top: 76px;
  border-top: 1px solid var(--line);
}

.tab-head {
  display: flex;
  gap: 28px;
  border-bottom: 1px solid var(--line);
}

.tab-button {
  position: relative;
  padding: 18px 0;
  border: 0;
  background: transparent;
  color: var(--ink-soft);
  font-size: 13px;
  cursor: pointer;
}

.tab-button.active {
  color: var(--ink);
}

.tab-button.active::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: var(--forest);
}

.tab-panel {
  padding: 34px 0 20px;
}

.detail-copy {
  max-width: 720px;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 2;
}

.detail-copy :deep(p) {
  margin: 0 0 16px;
}

.spec-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  margin-top: 28px;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.spec-grid div {
  padding: 16px 14px;
  border-right: 1px solid var(--line);
}

.spec-grid div:last-child {
  border-right: 0;
}

.spec-grid span {
  display: block;
  margin-bottom: 5px;
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.1em;
}

.spec-grid strong {
  font-size: 11px;
  font-weight: 500;
}

.review-empty,
.detail-empty {
  padding: 56px 0;
  text-align: center;
}

.empty-mark {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 26px;
}

.review-empty p + p,
.detail-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

@media (max-width: 980px) {
  .detail-grid {
    grid-template-columns: 1fr;
    gap: 36px;
  }

  .gallery {
    position: static;
  }

  .spec-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 560px) {
  .detail-actions {
    flex-direction: column;
  }

  .gallery-notes {
    grid-template-columns: 1fr;
  }

  .gallery-notes div {
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }

  .gallery-notes div:last-child {
    border-bottom: 0;
  }

  .spec-grid {
    grid-template-columns: 1fr;
  }

  .spec-grid div {
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }

  .spec-grid div:last-child {
    border-bottom: 0;
  }
}
</style>
