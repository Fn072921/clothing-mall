<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { cancelOrder, confirmOrder, getOrders } from '@/api/order'
import { ORDER_STATUS_OPTIONS } from '@/utils/orderStatus'
import OrderStatusTag from '@/components/OrderStatusTag.vue'

const router = useRouter()
const loading = ref(false)
const orders = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(5)
const status = ref(null)

const statusOptions = ORDER_STATUS_OPTIONS

async function fetchOrders() {
  loading.value = true
  try {
    const params = { pageNum: pageNum.value, pageSize: pageSize.value }
    if (status.value !== null) {
      params.status = status.value
    }
    const data = await getOrders(params)
    orders.value = data.list || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function selectStatus(value) {
  status.value = value
  pageNum.value = 1
  fetchOrders()
}

function handlePageChange(page) {
  pageNum.value = page
  fetchOrders()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

async function cancel(order) {
  try {
    await ElMessageBox.confirm('确定取消这笔订单吗？取消后库存会自动回补。', '取消订单', {
      type: 'warning',
      confirmButtonText: '取消订单',
      cancelButtonText: '再想想',
    })
    await cancelOrder(order.orderNo)
    ElMessage.success('订单已取消')
    fetchOrders()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

async function confirmReceipt(order) {
  try {
    await ElMessageBox.confirm('确认已经收到商品了吗？', '确认收货', {
      type: 'info',
      confirmButtonText: '确认收货',
      cancelButtonText: '取消',
    })
    await confirmOrder(order.orderNo)
    ElMessage.success('已确认收货')
    fetchOrders()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(fetchOrders)
</script>

<template>
  <section class="container orders-page">
    <header class="orders-head">
      <p class="kicker">我的订单</p>
      <h1>每一件衣服的旅程</h1>
      <p class="orders-lede">查看订单进度、支付、取消或确认收货。</p>
    </header>

    <div class="order-tabs" role="tablist">
      <button
        v-for="option in statusOptions"
        :key="String(option.value)"
        type="button"
        class="order-tab"
        :class="{ active: status === option.value }"
        @click="selectStatus(option.value)"
      >
        {{ option.label }}
      </button>
    </div>

    <div v-if="orders.length" class="order-list" v-loading="loading">
      <article v-for="order in orders" :key="order.orderNo" class="order-card">
        <header class="order-card-head">
          <div class="order-meta">
            <span class="order-no">{{ order.orderNo }}</span>
            <span class="order-time">{{ order.createTime }}</span>
          </div>
          <OrderStatusTag :status="order.status" />
        </header>

        <div class="order-items">
          <div v-for="item in order.items" :key="item.skuId" class="order-item">
            <img :src="item.productImage || '/images/seed/p1.svg'" :alt="item.productName" />
            <div class="order-item-info">
              <strong>{{ item.productName }}</strong>
              <span>{{ item.colorName || '—' }} / {{ item.sizeName || '—' }}</span>
            </div>
            <span class="order-item-price price">¥ {{ Number(item.price).toFixed(2) }}</span>
            <span class="order-item-qty">× {{ item.quantity }}</span>
          </div>
        </div>

        <footer class="order-card-footer">
          <div class="order-total">
            <span>共 {{ order.itemCount }} 件</span>
            <span>实付 <strong class="price">¥ {{ Number(order.payAmount).toFixed(2) }}</strong></span>
          </div>
          <div class="order-actions">
            <el-button
              v-if="order.status === 0"
              type="primary"
              size="small"
              @click="router.push(`/pay/${order.orderNo}`)"
            >
              去支付
            </el-button>
            <el-button
              v-if="order.status === 0"
              size="small"
              @click="cancel(order)"
            >
              取消订单
            </el-button>
            <el-button
              v-if="order.status === 2"
              type="primary"
              size="small"
              @click="confirmReceipt(order)"
            >
              确认收货
            </el-button>
            <el-button size="small" @click="router.push(`/orders/${order.orderNo}`)">
              查看详情
            </el-button>
          </div>
        </footer>
      </article>

      <div v-if="total > pageSize" class="pagination-row">
        <el-pagination
          background
          layout="prev, pager, next"
          :total="total"
          :page-size="pageSize"
          :current-page="pageNum"
          @current-change="handlePageChange"
        />
      </div>
    </div>

    <div v-else-if="!loading" class="orders-empty">
      <p class="empty-mark">这里还没有订单</p>
      <p>去挑一件适合日常的单品，开始你的第一笔订单。</p>
      <el-button type="primary" @click="router.push('/products')">浏览全部商品</el-button>
    </div>
  </section>
</template>

<style scoped>
.orders-page {
  padding: 56px 0 20px;
}

.orders-head h1 {
  font-size: clamp(36px, 4.4vw, 56px);
}

.orders-lede {
  margin: 12px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
}

.order-tabs {
  display: flex;
  gap: 22px;
  margin-top: 34px;
  overflow-x: auto;
  border-bottom: 1px solid var(--line);
}

.order-tab {
  position: relative;
  padding: 0 0 13px;
  border: 0;
  background: transparent;
  color: var(--ink-soft);
  font-size: 12px;
  white-space: nowrap;
  cursor: pointer;
}

.order-tab.active {
  color: var(--ink);
}

.order-tab.active::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: var(--forest);
}

.order-list {
  margin-top: 22px;
}

.order-card {
  margin-bottom: 16px;
  border: 1px solid var(--line);
  background: var(--white);
}

.order-card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--line);
  background: var(--paper);
}

.order-meta {
  display: flex;
  align-items: baseline;
  gap: 16px;
  min-width: 0;
}

.order-no {
  font-size: 11px;
  letter-spacing: 0.03em;
}

.order-time {
  color: var(--ink-soft);
  font-size: 10px;
}

.order-items {
  padding: 4px 20px;
}

.order-item {
  display: grid;
  grid-template-columns: 58px minmax(0, 1fr) 90px 50px;
  gap: 14px;
  align-items: center;
  padding: 14px 0;
  border-bottom: 1px solid var(--line);
}

.order-item:last-child {
  border-bottom: 0;
}

.order-item img {
  width: 54px;
  height: 68px;
  object-fit: cover;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.order-item-info {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 0;
}

.order-item-info strong {
  overflow: hidden;
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.order-item-info span {
  color: var(--ink-soft);
  font-size: 11px;
}

.order-item-price,
.order-item-qty {
  color: var(--ink-soft);
  font-size: 11px;
}

.order-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  padding: 14px 20px;
  border-top: 1px solid var(--line);
  background: var(--paper);
}

.order-total {
  display: flex;
  align-items: baseline;
  gap: 16px;
  color: var(--ink-soft);
  font-size: 11px;
}

.order-total strong {
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
}

.order-actions {
  display: flex;
  gap: 8px;
}

.pagination-row {
  display: flex;
  justify-content: center;
  padding: 32px 0 12px;
}

.pagination-row :deep(.el-pagination.is-background .el-pager li.is-active) {
  background: var(--forest);
}

.orders-empty {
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

.orders-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

@media (max-width: 700px) {
  .order-card-head,
  .order-card-footer {
    align-items: flex-start;
    flex-direction: column;
  }

  .order-item {
    grid-template-columns: 58px minmax(0, 1fr);
  }

  .order-item-price,
  .order-item-qty {
    grid-column: 2;
  }

  .order-actions {
    flex-wrap: wrap;
  }
}
</style>
