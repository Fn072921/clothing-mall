<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { cancelAdminOrder, getAdminOrder, shipOrder } from '@/api/adminOrder'
import OrderStatusTag from '@/components/OrderStatusTag.vue'

const route = useRoute()
const router = useRouter()
const order = ref(null)
const loading = ref(false)

const shipDialogVisible = ref(false)
const shipSaving = ref(false)
const shipForm = reactive({
  logisticsCompany: '',
  logisticsNo: '',
})

const statusHint = computed(() => {
  switch (order.value?.status) {
    case 0:
      return '订单待付款，可以取消。'
    case 1:
      return '用户已付款，等待发货。'
    case 2:
      return '已发货，等待用户确认收货。'
    case 3:
      return '订单已完成。'
    case 4:
      return '订单已取消，库存已回补。'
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
    order.value = await getAdminOrder(route.params.orderNo)
  } catch {
    order.value = null
  } finally {
    loading.value = false
  }
}

function openShip() {
  shipForm.logisticsCompany = order.value?.logisticsCompany || ''
  shipForm.logisticsNo = order.value?.logisticsNo || ''
  shipDialogVisible.value = true
}

async function submitShip() {
  if (!shipForm.logisticsCompany.trim() || !shipForm.logisticsNo.trim()) {
    ElMessage.warning('请填写物流公司和物流单号')
    return
  }
  shipSaving.value = true
  try {
    await shipOrder(order.value.orderNo, {
      logisticsCompany: shipForm.logisticsCompany.trim(),
      logisticsNo: shipForm.logisticsNo.trim(),
    })
    ElMessage.success('订单已发货')
    shipDialogVisible.value = false
    fetchOrder()
  } catch {
    // The request interceptor displays the error message.
  } finally {
    shipSaving.value = false
  }
}

async function cancelOrder() {
  try {
    await ElMessageBox.confirm('确定取消这笔订单吗？取消后库存会自动回补。', '取消订单', {
      type: 'warning',
      confirmButtonText: '取消订单',
      cancelButtonText: '再想想',
    })
    await cancelAdminOrder(order.value.orderNo)
    ElMessage.success('订单已取消')
    fetchOrder()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(fetchOrder)
</script>

<template>
  <div class="admin-page order-detail-page" v-loading="loading">
    <nav class="admin-breadcrumb">
      <router-link to="/admin/orders">订单管理</router-link>
      <span>/</span>
      <span>{{ route.params.orderNo }}</span>
    </nav>

    <div v-if="order">
      <header class="admin-page-head">
        <div>
          <p class="kicker">订单处理</p>
          <h2>订单详情</h2>
          <p class="page-lede">{{ order.orderNo }}</p>
        </div>
        <div class="head-actions">
          <el-button v-if="order.status === 1" type="primary" @click="openShip">发货</el-button>
          <el-button
            v-if="order.status === 0 || order.status === 1"
            @click="cancelOrder"
          >
            取消订单
          </el-button>
          <el-button @click="router.push('/admin/orders')">返回列表</el-button>
        </div>
      </header>

      <section class="status-banner" :class="`banner-${order.status}`">
        <div>
          <p class="status-hint">{{ statusHint }}</p>
          <p class="status-sub">下单时间：{{ order.createTime }}</p>
        </div>
        <OrderStatusTag :status="order.status" />
      </section>

      <div class="detail-grid">
        <div class="detail-main">
          <section class="detail-panel">
            <h2>收货信息</h2>
            <p class="receiver">{{ order.receiver }} <span>{{ order.phone }}</span></p>
            <p class="muted">{{ order.addressSnapshot }}</p>
          </section>

          <section class="detail-panel">
            <h2>商品清单</h2>
            <div class="detail-items">
              <div v-for="item in order.items" :key="item.skuId" class="detail-item">
                <img :src="item.productImage || '/images/seed/p1.svg'" :alt="item.productName" />
                <div class="detail-item-info">
                  <strong>{{ item.productName }}</strong>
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
              <div>
                <dt>物流公司</dt>
                <dd>{{ order.logisticsCompany || '—' }}</dd>
              </div>
              <div>
                <dt>物流单号</dt>
                <dd>{{ order.logisticsNo || '—' }}</dd>
              </div>
              <div>
                <dt>发货时间</dt>
                <dd>{{ order.shipTime || '—' }}</dd>
              </div>
              <div>
                <dt>完成时间</dt>
                <dd>{{ order.finishTime || '—' }}</dd>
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
      <p>订单号可能不正确。</p>
      <el-button type="primary" @click="router.push('/admin/orders')">返回订单列表</el-button>
    </div>

    <el-dialog v-model="shipDialogVisible" title="订单发货" width="420px">
      <p class="ship-order-no">订单号：{{ order?.orderNo }}</p>
      <el-form label-position="top">
        <el-form-item label="物流公司">
          <el-input v-model="shipForm.logisticsCompany" maxlength="50" placeholder="例如：顺丰速运" />
        </el-form-item>
        <el-form-item label="物流单号">
          <el-input v-model="shipForm.logisticsNo" maxlength="50" placeholder="请输入物流单号" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="shipDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="shipSaving" @click="submitShip">确认发货</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.order-detail-page {
  max-width: 1240px;
}

.admin-breadcrumb {
  display: flex;
  gap: 8px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
  color: var(--ink-soft);
  font-size: 11px;
}

.admin-breadcrumb a:hover {
  color: var(--ink);
}

.admin-page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 0;
}

.admin-page-head h2 {
  font-size: clamp(26px, 3vw, 36px);
}

.page-lede {
  margin: 8px 0 0;
  color: var(--ink-soft);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

.head-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.status-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 20px 22px;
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
  font-size: 18px;
}

.status-sub {
  margin: 5px 0 0;
  color: var(--ink-soft);
  font-size: 10px;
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

.receiver {
  margin: 0;
  font-size: 13px;
}

.receiver span {
  margin-left: 12px;
  color: var(--ink-soft);
  font-size: 11px;
}

.detail-panel .muted {
  margin: 8px 0 0;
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

.detail-item-info strong {
  overflow: hidden;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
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

.ship-order-no {
  margin: 0 0 18px;
  color: var(--ink-soft);
  font-size: 11px;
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
  .admin-page-head,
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
