<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useCartStore } from '@/stores/cart'

const router = useRouter()
const cartStore = useCartStore()
const removing = ref(null)

onMounted(() => {
  cartStore.fetchCart().catch(() => {})
})

async function toggleChecked(item, checked) {
  try {
    await cartStore.toggleChecked(item.id, checked)
  } catch {
    // The request interceptor displays the error message.
  }
}

async function changeQuantity(item, quantity) {
  if (!quantity || quantity === item.quantity) {
    return
  }
  try {
    await cartStore.updateQuantity(item.id, quantity)
  } catch {
    // The request interceptor displays the error message.
  }
}

async function removeItem(item) {
  try {
    await ElMessageBox.confirm(`确定从购物车移除「${item.productName || '该商品'}」吗？`, '移除商品', {
      type: 'warning',
      confirmButtonText: '移除',
      cancelButtonText: '取消',
    })
    removing.value = item.id
    await cartStore.remove(item.id)
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  } finally {
    removing.value = null
  }
}

async function checkAll(checked) {
  try {
    await cartStore.checkAll(checked)
  } catch {
    // The request interceptor displays the error message.
  }
}

function checkout() {
  if (!cartStore.selectedItems.length) {
    ElMessage.warning('请先选择要结算的商品')
    return
  }
  router.push('/checkout?fromCart=true')
}
</script>

<template>
  <section class="container cart-page">
    <header class="cart-head">
      <div>
        <p class="kicker">购物车</p>
        <h1>把喜欢的先放进来</h1>
      </div>
      <span class="cart-count">共 {{ cartStore.count }} 件</span>
    </header>

    <div v-if="cartStore.items.length" class="cart-content" v-loading="cartStore.loading">
      <div class="cart-table-head">
        <span></span>
        <span>商品</span>
        <span>单价</span>
        <span>数量</span>
        <span>小计</span>
        <span></span>
      </div>

      <div
        v-for="item in cartStore.items"
        :key="item.id"
        class="cart-row"
        :class="{ invalid: item.invalid }"
      >
        <el-checkbox
          :model-value="item.checked === 1"
          :disabled="item.invalid"
          aria-label="选择商品"
          @change="toggleChecked(item, $event)"
        />

        <div class="cart-product">
          <router-link v-if="item.productId" :to="`/products/${item.productId}`" class="cart-image">
            <img :src="item.productImage || '/images/seed/p1.svg'" :alt="item.productName || '商品'" />
          </router-link>
          <div v-else class="cart-image fallback">衣</div>
          <div class="cart-product-info">
            <router-link
              v-if="item.productId"
              :to="`/products/${item.productId}`"
              class="cart-product-name"
            >
              {{ item.productName || '商品已失效' }}
            </router-link>
            <span v-else class="cart-product-name">商品已失效</span>
            <span class="cart-spec">
              {{ item.colorName || '—' }} / {{ item.sizeName || '—' }}
            </span>
            <span v-if="item.invalid" class="invalid-reason">{{ item.invalidReason }}</span>
          </div>
        </div>

        <span class="cart-price price">¥ {{ Number(item.price || 0).toFixed(2) }}</span>

        <div class="cart-quantity">
          <el-input-number
            :model-value="item.quantity"
            :min="1"
            :max="Math.max(item.stock || 1, 1)"
            :disabled="item.invalid"
            size="small"
            @change="changeQuantity(item, $event)"
          />
        </div>

        <span class="cart-subtotal price">¥ {{ Number(item.subtotal || 0).toFixed(2) }}</span>

        <el-button
          link
          type="danger"
          :loading="removing === item.id"
          @click="removeItem(item)"
        >
          移除
        </el-button>
      </div>

      <div class="cart-summary">
        <div class="summary-left">
          <el-checkbox :model-value="cartStore.allChecked" @change="checkAll">
            全选
          </el-checkbox>
          <span class="summary-note">已选 {{ cartStore.selectedCount }} 件</span>
        </div>
        <div class="summary-right">
          <span class="summary-label">合计</span>
          <span class="summary-total price">¥ {{ cartStore.totalAmount.toFixed(2) }}</span>
          <el-button type="primary" size="large" @click="checkout">去结算</el-button>
        </div>
      </div>
    </div>

    <div v-else class="cart-empty">
      <svg class="empty-art" viewBox="0 0 220 180" aria-hidden="true">
        <path
          d="M60 54 L88 42 Q110 56 132 42 L160 54 L182 92 L158 108 L148 92 L148 150 L72 150 L72 92 L62 108 L38 92 Z"
          fill="none"
          stroke="currentColor"
          stroke-width="1.5"
          stroke-linejoin="round"
        />
        <path d="M88 42 Q110 76 132 42" fill="none" stroke="currentColor" stroke-width="1.5" />
        <path d="M60 120 H148" stroke="currentColor" stroke-width="1" stroke-dasharray="4 5" />
      </svg>
      <p class="empty-mark">购物车还是空的</p>
      <p>去逛逛本季精选，挑一件适合日常的单品。</p>
      <el-button type="primary" @click="router.push('/products')">浏览全部商品</el-button>
    </div>
  </section>
</template>

<style scoped>
.cart-page {
  padding: 56px 0 20px;
}

.cart-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
}

.cart-head h1 {
  font-size: clamp(36px, 4.4vw, 56px);
}

.cart-count {
  color: var(--ink-soft);
  font-size: 11px;
  letter-spacing: 0.06em;
}

.cart-content {
  margin-top: 40px;
  border-top: 1px solid var(--line);
}

.cart-table-head,
.cart-row {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) 110px 130px 110px 64px;
  gap: 16px;
  align-items: center;
}

.cart-table-head {
  padding: 12px 0;
  border-bottom: 1px solid var(--line);
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.08em;
}

.cart-row {
  padding: 20px 0;
  border-bottom: 1px solid var(--line);
}

.cart-row.invalid {
  opacity: 0.55;
}

.cart-product {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.cart-image {
  display: block;
  flex: 0 0 auto;
  width: 76px;
  height: 96px;
  overflow: hidden;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.cart-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cart-image.fallback {
  display: grid;
  place-items: center;
  color: var(--ink-soft);
  font-family: var(--font-serif);
}

.cart-product-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.cart-product-name {
  overflow: hidden;
  color: var(--ink);
  font-size: 14px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.cart-product-name:hover {
  color: var(--forest);
}

.cart-spec {
  color: var(--ink-soft);
  font-size: 11px;
}

.invalid-reason {
  color: #a05b56;
  font-size: 11px;
}

.cart-price,
.cart-subtotal {
  font-size: 13px;
}

.cart-subtotal {
  font-weight: 600;
}

.cart-summary {
  position: sticky;
  bottom: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  margin-top: 0;
  padding: 18px 0;
  border-top: 1px solid var(--ink);
  background: rgba(246, 242, 233, 0.94);
  backdrop-filter: blur(10px);
}

.summary-left,
.summary-right {
  display: flex;
  align-items: center;
  gap: 14px;
}

.summary-note {
  color: var(--ink-soft);
  font-size: 11px;
}

.summary-label {
  color: var(--ink-soft);
  font-size: 12px;
}

.summary-total {
  font-family: var(--font-serif);
  font-size: 28px;
}

.cart-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 40px;
  padding: 56px 0 72px;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  text-align: center;
}

.empty-art {
  width: 150px;
  height: auto;
  margin-bottom: 24px;
  color: var(--forest);
  opacity: 0.8;
}

.empty-mark {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 28px;
}

.cart-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

@media (max-width: 900px) {
  .cart-table-head {
    display: none;
  }

  .cart-row {
    grid-template-columns: 26px minmax(0, 1fr) 64px;
    gap: 12px;
    align-items: start;
  }

  .cart-price {
    display: none;
  }

  .cart-quantity,
  .cart-subtotal {
    grid-column: 2;
    justify-self: start;
  }

  .cart-row > .el-button {
    grid-column: 3;
    grid-row: 1;
  }
}

@media (max-width: 560px) {
  .cart-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .cart-summary {
    align-items: flex-start;
    flex-direction: column;
  }

  .summary-right {
    width: 100%;
    justify-content: space-between;
  }
}
</style>
