<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getOrder, payOrder } from '@/api/order'

const route = useRoute()
const router = useRouter()
const order = ref(null)
const loading = ref(false)
const paying = ref(false)
const payType = ref(1)

const canPay = computed(() => order.value?.status === 0)

async function fetchOrder() {
  loading.value = true
  try {
    order.value = await getOrder(route.params.orderNo)
  } catch {
    order.value = null
  } finally {
    loading.value = false
  }
}

async function pay() {
  if (!canPay.value) {
    return
  }
  paying.value = true
  try {
    await payOrder(order.value.orderNo, payType.value)
    ElMessage.success('支付成功')
    router.push(`/orders/${order.value.orderNo}`)
  } catch {
    // The request interceptor displays the error message.
  } finally {
    paying.value = false
  }
}

onMounted(fetchOrder)
</script>

<template>
  <section class="container pay-page" v-loading="loading">
    <header class="pay-head">
      <p class="kicker">订单支付</p>
      <h1>最后一步，完成支付</h1>
      <p class="pay-lede">这是课程设计中的模拟支付，不会产生真实扣款。</p>
    </header>

    <div v-if="order" class="pay-grid">
      <section class="pay-panel">
        <div class="panel-head">
          <h2>订单信息</h2>
          <span class="order-no">{{ order.orderNo }}</span>
        </div>

        <div class="pay-items">
          <div v-for="item in order.items" :key="item.skuId" class="pay-item">
            <img :src="item.productImage || '/images/seed/p1.svg'" :alt="item.productName" />
            <div class="pay-item-info">
              <strong>{{ item.productName }}</strong>
              <span>{{ item.colorName || '—' }} / {{ item.sizeName || '—' }} · ×{{ item.quantity }}</span>
            </div>
            <span class="price">¥ {{ Number(item.subtotal).toFixed(2) }}</span>
          </div>
        </div>

        <div class="pay-address">
          <span>收货信息</span>
          <p>{{ order.receiver }} {{ order.phone }}</p>
          <p class="muted">{{ order.addressSnapshot }}</p>
        </div>
      </section>

      <aside class="pay-methods">
        <p class="kicker">支付方式</p>
        <div class="method-list">
          <button
            type="button"
            class="method-card"
            :class="{ active: payType === 1 }"
            @click="payType = 1"
          >
            <span class="method-dot alipay"></span>
            <span>
              <strong>支付宝</strong>
              <small>模拟支付</small>
            </span>
          </button>
          <button
            type="button"
            class="method-card"
            :class="{ active: payType === 2 }"
            @click="payType = 2"
          >
            <span class="method-dot wechat"></span>
            <span>
              <strong>微信支付</strong>
              <small>模拟支付</small>
            </span>
          </button>
        </div>

        <div class="pay-amount-row">
          <span>应付金额</span>
          <strong class="price">¥ {{ Number(order.payAmount).toFixed(2) }}</strong>
        </div>
        <p class="pay-note">请在 30 分钟内完成支付。当前版本不会自动取消超时订单。</p>

        <template v-if="canPay">
          <el-button
            type="primary"
            size="large"
            class="pay-button"
            :loading="paying"
            @click="pay"
          >
            确认支付（模拟）
          </el-button>
        </template>
        <template v-else>
          <el-alert
            class="paid-alert"
            :title="order.status === 1 ? '该订单已支付' : '该订单当前不可支付'"
            type="success"
            :closable="false"
            show-icon
          />
          <el-button class="pay-button" @click="router.push(`/orders/${order.orderNo}`)">
            查看订单详情
          </el-button>
        </template>

        <router-link to="/orders" class="back-link">返回我的订单</router-link>
      </aside>
    </div>

    <div v-else-if="!loading" class="pay-empty">
      <p class="empty-mark">没有找到这笔订单</p>
      <p>订单可能已取消，或者链接不正确。</p>
      <el-button type="primary" @click="router.push('/orders')">返回我的订单</el-button>
    </div>
  </section>
</template>

<style scoped>
.pay-page {
  padding: 56px 0 20px;
}

.pay-head h1 {
  font-size: clamp(36px, 4.4vw, 56px);
}

.pay-lede {
  margin: 12px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
}

.pay-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 380px;
  gap: 22px;
  align-items: start;
  margin-top: 36px;
}

.pay-panel,
.pay-methods {
  padding: 24px;
  border: 1px solid var(--line);
  background: var(--white);
}

.panel-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
}

.panel-head h2 {
  font-size: 20px;
}

.order-no {
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.04em;
}

.pay-items {
  margin-top: 18px;
  border-top: 1px solid var(--line);
}

.pay-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
}

.pay-item img {
  width: 54px;
  height: 68px;
  object-fit: cover;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.pay-item-info {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.pay-item-info strong {
  overflow: hidden;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pay-item-info span {
  color: var(--ink-soft);
  font-size: 11px;
}

.pay-address {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px dashed var(--line);
}

.pay-address > span {
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.08em;
}

.pay-address p {
  margin: 7px 0 0;
  font-size: 12px;
}

.pay-methods {
  position: sticky;
  top: 112px;
}

.method-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 18px 0 22px;
}

.method-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px 14px;
  border: 1px solid var(--line);
  background: var(--paper);
  text-align: left;
  cursor: pointer;
  transition:
    border-color 200ms ease,
    box-shadow 200ms ease;
}

.method-card.active {
  border-color: var(--forest);
  box-shadow: inset 0 0 0 1px var(--forest);
}

.method-card span:last-child {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.method-card strong {
  font-size: 13px;
  font-weight: 600;
}

.method-card small {
  color: var(--ink-soft);
  font-size: 10px;
}

.method-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.method-dot.alipay {
  background: #1677ff;
}

.method-dot.wechat {
  background: #07c160;
}

.pay-amount-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
  font-size: 12px;
}

.pay-amount-row strong {
  font-family: var(--font-serif);
  font-size: 30px;
  font-weight: 600;
}

.pay-note {
  margin: 12px 0 20px;
  color: var(--ink-soft);
  font-size: 10px;
  line-height: 1.7;
}

.pay-button {
  width: 100%;
  height: 46px;
}

.paid-alert {
  margin-bottom: 12px;
}

.back-link {
  display: block;
  margin-top: 16px;
  color: var(--ink-soft);
  font-size: 11px;
  text-align: center;
}

.pay-empty {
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

.pay-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

@media (max-width: 980px) {
  .pay-grid {
    grid-template-columns: 1fr;
  }

  .pay-methods {
    position: static;
  }
}
</style>
