<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getAddresses } from '@/api/address'
import { createOrder, previewOrder } from '@/api/order'
import { useCartStore } from '@/stores/cart'

const route = useRoute()
const router = useRouter()
const cartStore = useCartStore()

const loading = ref(false)
const submitting = ref(false)
const addresses = ref([])
const selectedAddressId = ref(null)
const preview = ref(null)
const remark = ref('')

const fromCart = computed(() => String(route.query.fromCart) === 'true')
const directItems = computed(() => {
  if (fromCart.value) {
    return []
  }
  const skuId = Number(route.query.skuId)
  const quantity = Number(route.query.quantity || 1)
  if (!skuId || !quantity) {
    return []
  }
  return [{ skuId, quantity }]
})

const requestPayload = computed(() => ({
  fromCart: fromCart.value,
  items: directItems.value,
}))

async function fetchCheckout() {
  if (!fromCart.value && !directItems.value.length) {
    ElMessage.warning('请选择要购买的商品')
    router.replace('/products')
    return
  }

  loading.value = true
  try {
    const [addressList, previewData] = await Promise.all([
      getAddresses(),
      previewOrder(requestPayload.value),
    ])
    addresses.value = addressList
    const defaultAddress =
      addressList.find((address) => address.isDefault === 1) || addressList[0]
    selectedAddressId.value = defaultAddress?.id ?? null
    preview.value = previewData
  } catch {
    preview.value = null
  } finally {
    loading.value = false
  }
}

async function submitOrder() {
  if (!selectedAddressId.value) {
    ElMessage.warning('请选择收货地址')
    return
  }
  if (!preview.value?.items?.length) {
    ElMessage.warning('订单中没有商品')
    return
  }

  submitting.value = true
  try {
    const orderNo = await createOrder({
      addressId: selectedAddressId.value,
      fromCart: fromCart.value,
      items: directItems.value,
      remark: remark.value,
    })
    if (fromCart.value) {
      await cartStore.fetchCart().catch(() => {})
    }
    ElMessage.success('订单已创建')
    router.push(`/pay/${orderNo}`)
  } catch {
    // The request interceptor displays the error message.
  } finally {
    submitting.value = false
  }
}

function goAddAddress() {
  router.push({ path: '/addresses', query: { redirect: route.fullPath } })
}

onMounted(fetchCheckout)
</script>

<template>
  <section class="container checkout-page" v-loading="loading">
    <header class="checkout-head">
      <p class="kicker">确认订单</p>
      <h1>最后确认一下</h1>
      <p class="checkout-lede">选择收货地址，确认商品和金额后提交订单。</p>
    </header>

    <div v-if="preview" class="checkout-grid">
      <div class="checkout-main">
        <section class="checkout-section">
          <div class="section-head">
            <h2>收货地址</h2>
            <button type="button" class="text-button" @click="goAddAddress">
              {{ addresses.length ? '管理地址' : '新增地址' }}
            </button>
          </div>

          <div v-if="addresses.length" class="address-list">
            <button
              v-for="address in addresses"
              :key="address.id"
              type="button"
              class="checkout-address"
              :class="{ active: selectedAddressId === address.id }"
              @click="selectedAddressId = address.id"
            >
              <span class="address-line">
                <strong>{{ address.receiver }}</strong>
                <span>{{ address.phone }}</span>
                <span v-if="address.isDefault === 1" class="default-badge">默认</span>
              </span>
              <span class="address-full">{{ address.fullAddress }}</span>
            </button>
          </div>

          <div v-else class="address-missing">
            <p>还没有收货地址，先添加一个吧。</p>
            <el-button type="primary" @click="goAddAddress">新增收货地址</el-button>
          </div>
        </section>

        <section class="checkout-section">
          <div class="section-head">
            <h2>商品清单</h2>
            <span class="section-note">共 {{ preview.items.length }} 个规格</span>
          </div>
          <div class="checkout-items">
            <div v-for="item in preview.items" :key="item.skuId" class="checkout-item">
              <div class="checkout-product">
                <img :src="item.productImage || '/images/seed/p1.svg'" :alt="item.productName" />
                <div>
                  <strong>{{ item.productName }}</strong>
                  <span>{{ item.colorName || '—' }} / {{ item.sizeName || '—' }}</span>
                </div>
              </div>
              <span class="price">¥ {{ Number(item.price).toFixed(2) }}</span>
              <span class="quantity">× {{ item.quantity }}</span>
              <span class="subtotal price">¥ {{ Number(item.subtotal).toFixed(2) }}</span>
            </div>
          </div>
        </section>

        <section class="checkout-section">
          <div class="section-head">
            <h2>订单备注</h2>
          </div>
          <el-input
            v-model="remark"
            type="textarea"
            :rows="3"
            maxlength="255"
            show-word-limit
            placeholder="选填，例如发货时间、包装要求等"
          />
        </section>
      </div>

      <aside class="summary-panel">
        <p class="kicker">金额明细</p>
        <div class="summary-row">
          <span>商品金额</span>
          <span class="price">¥ {{ Number(preview.totalAmount).toFixed(2) }}</span>
        </div>
        <div class="summary-row">
          <span>运费</span>
          <span class="price">
            {{ Number(preview.freightAmount) === 0 ? '免运费' : `¥ ${Number(preview.freightAmount).toFixed(2)}` }}
          </span>
        </div>
        <p class="freight-note">满 99 元免运费，未满收取 10 元。</p>
        <div class="summary-total-row">
          <span>应付金额</span>
          <strong class="price">¥ {{ Number(preview.payAmount).toFixed(2) }}</strong>
        </div>
        <el-button
          type="primary"
          size="large"
          class="submit-order"
          :disabled="!addresses.length"
          :loading="submitting"
          @click="submitOrder"
        >
          提交订单
        </el-button>
        <router-link to="/cart" class="back-link">返回购物车</router-link>
      </aside>
    </div>

    <div v-else-if="!loading" class="checkout-empty">
      <p class="empty-mark">订单里还没有商品</p>
      <p>先挑选商品，再回来结算。</p>
      <el-button type="primary" @click="router.push('/products')">浏览全部商品</el-button>
    </div>
  </section>
</template>

<style scoped>
.checkout-page {
  padding: 56px 0 20px;
}

.checkout-head h1 {
  font-size: clamp(36px, 4.4vw, 56px);
}

.checkout-lede {
  margin: 12px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
}

.checkout-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  gap: 22px;
  align-items: start;
  margin-top: 36px;
}

.checkout-section {
  margin-bottom: 18px;
  padding: 22px;
  border: 1px solid var(--line);
  background: var(--white);
}

.section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 16px;
}

.section-head h2 {
  font-size: 19px;
}

.section-note {
  color: var(--ink-soft);
  font-size: 10px;
}

.text-button {
  padding: 0 0 2px;
  border: 0;
  border-bottom: 1px solid var(--ink);
  background: transparent;
  color: var(--ink-soft);
  font-size: 11px;
  cursor: pointer;
}

.text-button:hover {
  color: var(--ink);
}

.address-list {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.checkout-address {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 15px;
  border: 1px solid var(--line);
  background: var(--paper);
  text-align: left;
  cursor: pointer;
  transition:
    border-color 200ms ease,
    box-shadow 200ms ease;
}

.checkout-address:hover {
  border-color: var(--ink-soft);
}

.checkout-address.active {
  border-color: var(--forest);
  box-shadow: inset 0 0 0 1px var(--forest);
}

.address-line {
  display: flex;
  align-items: baseline;
  gap: 10px;
  font-size: 12px;
}

.address-line strong {
  font-family: var(--font-serif);
  font-size: 16px;
  font-weight: 600;
}

.address-line span {
  color: var(--ink-soft);
}

.default-badge {
  padding: 1px 5px;
  border: 1px solid var(--forest);
  color: var(--forest) !important;
  font-size: 9px;
}

.address-full {
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.7;
}

.address-missing {
  padding: 20px;
  border: 1px dashed var(--line);
  text-align: center;
}

.address-missing p {
  margin: 0 0 14px;
  color: var(--ink-soft);
  font-size: 12px;
}

.checkout-items {
  display: flex;
  flex-direction: column;
}

.checkout-item {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 100px 60px 100px;
  gap: 14px;
  align-items: center;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
}

.checkout-item:last-child {
  border-bottom: 0;
}

.checkout-product {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.checkout-product img {
  flex: 0 0 auto;
  width: 58px;
  height: 72px;
  object-fit: cover;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.checkout-product div {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.checkout-product strong {
  overflow: hidden;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.checkout-product span {
  color: var(--ink-soft);
  font-size: 11px;
}

.checkout-item .price,
.checkout-item .quantity {
  font-size: 12px;
}

.checkout-item .subtotal {
  font-weight: 600;
}

.summary-panel {
  position: sticky;
  top: 112px;
  padding: 24px;
  border: 1px solid var(--line);
  background: var(--white);
}

.summary-row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-top: 14px;
  color: var(--ink-soft);
  font-size: 12px;
}

.freight-note {
  margin: 12px 0 0;
  color: var(--ink-soft);
  font-size: 10px;
}

.summary-total-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  margin-top: 20px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
  font-size: 12px;
}

.summary-total-row strong {
  font-family: var(--font-serif);
  font-size: 28px;
  font-weight: 600;
}

.submit-order {
  width: 100%;
  height: 44px;
  margin-top: 22px;
}

.back-link {
  display: block;
  margin-top: 16px;
  color: var(--ink-soft);
  font-size: 11px;
  text-align: center;
}

.back-link:hover {
  color: var(--ink);
}

.checkout-empty {
  margin-top: 36px;
  padding: 80px 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  text-align: center;
}

.empty-mark {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 28px;
}

.checkout-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

@media (max-width: 980px) {
  .checkout-grid {
    grid-template-columns: 1fr;
  }

  .summary-panel {
    position: static;
  }
}

@media (max-width: 560px) {
  .address-list {
    grid-template-columns: 1fr;
  }

  .checkout-item {
    grid-template-columns: minmax(0, 1fr) 80px;
  }

  .checkout-item .quantity {
    grid-column: 1;
  }

  .checkout-item .subtotal {
    grid-column: 2;
    text-align: right;
  }
}
</style>
