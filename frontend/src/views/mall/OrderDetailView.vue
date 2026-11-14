<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { cancelOrder, confirmOrder, getOrder } from '@/api/order'
import OrderStatusTag from '@/components/OrderStatusTag.vue'

const route = useRoute()
const router = useRouter()
const order = ref(null)
const loading = ref(false)

const statusHint = computed(() => {
  switch (order.value?.status) {
    case 0:
      return '订单已创建，等待付款。'
    case 1:
      return '已收到付款，商家正在准备发货。'
    case 2:
      return '商家已发货，请注意查收。'
    case 3:
      return '订单已完成，感谢你的购买。'
    case 4:
      return '订单已取消，库存已经回补。'
    default:
      return ''
  }
})

const payTypeLabel = computed(() => {
  if (order.value?.payType === 1) {
    return '支付宝'
  }
  if (order.value?.payType === 2) {
    return '微信支付'
  }
  return '未支付'
})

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

async function cancel() {
  try {
    await ElMessageBox.confirm('确定取消这笔订单吗？取消后库存会自动回补。', '取消订单', {
      type: 'warning',
      confirmButtonText: '取消订单',
      cancelButtonText: '再想想',
    })
    await cancelOrder(order.value.orderNo)
    ElMessage.success('订单已取消')
    fetchOrder()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

async function confirmReceipt() {
  try {
    await ElMessageBox.confirm('确认已经收到商品了吗？', '确认收货', {
      type: 'info',
      confirmButtonText: '确认收货',
      cancelButtonText: '取消',
    })
    await confirmOrder(order.value.orderNo)
    ElMessage.success('已确认收货')
    fetchOrder()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(fetchOrder)
</script>

<template>
  <section class="container order-detail-page" v-loading="loading">
    <nav class="breadcrumb" aria-label="面包屑">
      <router-link to="/orders">我的订单</router-link>
      <span>/</span>
      <span>{{ route.params.orderNo }}</span>
    </nav>

    <div v-if="order" class="order-detail">
      <header class="detail-head">
        <div>
          <p class="kicker">订单详情</p>
          <h1>{{ order.orderNo }}</h1>
        </div>
        <OrderStatusTag :status="order.status" />
      </header>

      <section class="status-banner" :class="`banner-${order.status}`">
        <div>
          <p class="status-hint">{{ statusHint }}</p>
          <p class="status-sub">下单时间：{{ order.createTime }}</p>
        </div>
        <div class="status-actions">
          <el-button
            v-if="order.status === 0"
            type="primary"
            @click="router.push(`/pay/${order.orderNo}`)"
          >
            去支付
          </el-button>
          <el-button v-if="order.status === 0" @click="cancel">取消订单</el-button>
          <el-button v-if="order.status === 2" type="primary" @click="confirmReceipt">
            确认收货
          </el-button>
          <el-button @click="router.push('/orders')">返回订单列表</el-button>
        </div>
      </section>

      <div class="detail-grid">
        <div class="detail-main">
          <section class="detail-panel">
            <h2>收货信息</h2>
            <div class="address-block">
              <p class="address-name">{{ order.receiver }} <span>{{ order.phone }}</span></p>
              <p class="muted">{{ order.addressSnapshot }}</p>
            </div>
          </section>

          <section class="detail-panel">
            <h2>商品清单</h2>
            <div class="detail-items">
              <div v-for="item in order.items" :key="item.skuId" class="detail-item">
                <img :src="item.productImage || '/images/seed/p1.svg'" :alt="item.productName" />
                <div class="detail-item-info">
                  <router-link :to="`/products/${item.productId}`" class="item-name">
                    {{ item.productName }}
                  </router-link>
                  <span>{{ item.colorName || '—' }} / {{ item.sizeName || '—' }}</span>
                  <span class="item-sku">{{ item.skuCode }}</span>
                </div>
                <span class="price">¥ {{ Number(item.price).toFixed(2) }}</span>
                <span class="quantity">× {{ item.quantity }}</span>
                <span class="subtotal price">¥ {{ Number(item.subtotal).toFixed(2) }}</span>
              </div>
            </div>
          </section>

          <section v-if="order.remark" class="detail-panel">
            <h2>订单备注</h2>
            <p class="remark">{{ order.remark }}</p>
          </section>
        </div>

        <aside class="detail-aside">
          <section class="detail-panel summary">
            <p class="kicker">金额明细</p>
            <div class="summary-row">
              <span>商品金额</span>
              <span class="price">¥ {{ Number(order.totalAmount).toFixed(2) }}</span>
            </div>
            <div class="summary-row">
              <span>运费</span>
              <span class="price">
                {{ Number(order.freightAmount) === 0 ? '免运费' : `¥ ${Number(order.freightAmount).toFixed(2)}` }}
              </span>
            </div>
            <div class="summary-total">
              <span>实付金额</span>
              <strong class="price">¥ {{ Number(order.payAmount).toFixed(2) }}</strong>
            </div>
          </section>

          <section class="detail-panel">
            <h2>订单信息</h2>
            <dl class="info-list">
              <div>
                <dt>订单号</dt>
                <dd>{{ order.orderNo }}</dd>
              </div>
              <div>
                <dt>支付方式</dt>
                <dd>{{ payTypeLabel }}</dd>
              </div>
              <div>
                <dt>付款时间</dt>
                <dd>{{ order.payTime || '—' }}</dd>
              </div>
              <div v-if="order.logisticsCompany">
                <dt>物流信息</dt>
                <dd>{{ order.logisticsCompany }} {{ order.logisticsNo }}</dd>
              </div>
              <div v-if="order.shipTime">
                <dt>发货时间</dt>
                <dd>{{ order.shipTime }}</dd>
              </div>
              <div v-if="order.finishTime">
                <dt>完成时间</dt>
                <dd>{{ order.finishTime }}</dd>
              </div>
              <div v-if="order.cancelTime">
                <dt>取消时间</dt>
                <dd>{{ order.cancelTime }}</dd>
              </div>
            </dl>
          </section>
        </aside>
      </div>
    </div>

    <div v-else-if="!loading" class="detail-empty">
      <p class="empty-mark">没有找到这笔订单</p>
      <p>订单可能已被删除，或者链接不正确。</p>
      <el-button type="primary" @click="router.push('/orders')">返回我的订单</el-button>
    </div>
  </section>
</template>

<style scoped>
.order-detail-page {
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

.detail-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 22px;
  padding: 30px 0 24px;
}

.detail-head h1 {
  font-size: clamp(24px, 3vw, 34px);
  font-variant-numeric: tabular-nums;
}

.status-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 22px 24px;
  border: 1px solid var(--line);
  background: var(--white);
}

.status-banner.banner-0 {
  border-left: 3px solid var(--rose);
}

.status-banner.banner-1 {
  border-left: 3px solid var(--butter);
}

.status-banner.banner-2 {
  border-left: 3px solid var(--forest);
}

.status-banner.banner-3 {
  border-left: 3px solid #8a9a86;
}

.status-banner.banner-4 {
  border-left: 3px solid var(--line);
}

.status-hint {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 19px;
}

.status-sub {
  margin: 6px 0 0;
  color: var(--ink-soft);
  font-size: 10px;
}

.status-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  gap: 20px;
  align-items: start;
  margin-top: 20px;
}

.detail-panel {
  margin-bottom: 16px;
  padding: 22px;
  border: 1px solid var(--line);
  background: var(--white);
}

.detail-panel h2 {
  margin-bottom: 16px;
  font-family: var(--font-serif);
  font-size: 18px;
}

.address-block p {
  margin: 0;
}

.address-name {
  font-size: 13px;
}

.address-name span {
  margin-left: 12px;
  color: var(--ink-soft);
  font-size: 11px;
}

.address-block .muted {
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.8;
}

.detail-items {
  display: flex;
  flex-direction: column;
}

.detail-item {
  display: grid;
  grid-template-columns: 60px minmax(0, 1fr) 90px 50px 90px;
  gap: 12px;
  align-items: center;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
}

.detail-item:last-child {
  border-bottom: 0;
}

.detail-item img {
  width: 56px;
  height: 70px;
  object-fit: cover;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.detail-item-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.item-name {
  overflow: hidden;
  font-size: 12px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-name:hover {
  color: var(--forest);
}

.detail-item-info span {
  color: var(--ink-soft);
  font-size: 10px;
}

.item-sku {
  letter-spacing: 0.04em;
}

.detail-item .price,
.detail-item .quantity,
.detail-item .subtotal {
  font-size: 11px;
}

.detail-item .subtotal {
  font-weight: 600;
}

.remark {
  margin: 0;
  color: var(--ink-soft);
  font-size: 12px;
  line-height: 1.9;
}

.detail-aside {
  position: sticky;
  top: 112px;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-top: 12px;
  color: var(--ink-soft);
  font-size: 12px;
}

.summary-total {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--line);
  font-size: 12px;
}

.summary-total strong {
  font-family: var(--font-serif);
  font-size: 28px;
  font-weight: 600;
}

.info-list {
  margin: 0;
}

.info-list div {
  display: grid;
  grid-template-columns: 78px minmax(0, 1fr);
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid rgba(216, 210, 196, 0.55);
  font-size: 11px;
}

.info-list div:last-child {
  border-bottom: 0;
}

.info-list dt {
  color: var(--ink-soft);
}

.info-list dd {
  margin: 0;
  word-break: break-all;
}

.detail-empty {
  padding: 80px 0;
  text-align: center;
}

.empty-mark {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 28px;
}

.detail-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

@media (max-width: 980px) {
  .detail-grid {
    grid-template-columns: 1fr;
  }

  .detail-aside {
    position: static;
  }
}

@media (max-width: 700px) {
  .detail-head,
  .status-banner {
    align-items: flex-start;
    flex-direction: column;
  }

  .detail-item {
    grid-template-columns: 60px minmax(0, 1fr);
  }

  .detail-item .price,
  .detail-item .quantity,
  .detail-item .subtotal {
    grid-column: 2;
  }
}
</style>
