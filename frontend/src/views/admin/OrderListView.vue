<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { cancelAdminOrder, getAdminOrders, shipOrder } from '@/api/adminOrder'
import OrderStatusTag from '@/components/OrderStatusTag.vue'

const router = useRouter()
const loading = ref(false)
const orders = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(10)
const orderNo = ref('')
const receiverPhone = ref('')
const status = ref(null)
const dateRange = ref([])

const shipDialogVisible = ref(false)
const shipSaving = ref(false)
const shipOrderNo = ref('')
const shipForm = reactive({
  logisticsCompany: '',
  logisticsNo: '',
})

const statusOptions = [
  { value: 0, label: '待付款' },
  { value: 1, label: '待发货' },
  { value: 2, label: '待收货' },
  { value: 3, label: '已完成' },
  { value: 4, label: '已取消' },
]

async function fetchOrders() {
  loading.value = true
  try {
    const params = { pageNum: pageNum.value, pageSize: pageSize.value }
    if (orderNo.value.trim()) {
      params.orderNo = orderNo.value.trim()
    }
    if (receiverPhone.value.trim()) {
      params.receiverPhone = receiverPhone.value.trim()
    }
    if (status.value !== null) {
      params.status = status.value
    }
    if (dateRange.value?.length === 2) {
      params.startDate = dateRange.value[0]
      params.endDate = dateRange.value[1]
    }
    const data = await getAdminOrders(params)
    orders.value = data.list || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function search() {
  pageNum.value = 1
  fetchOrders()
}

function reset() {
  orderNo.value = ''
  receiverPhone.value = ''
  status.value = null
  dateRange.value = []
  pageNum.value = 1
  fetchOrders()
}

function handlePageChange(page) {
  pageNum.value = page
  fetchOrders()
}

function openShip(order) {
  shipOrderNo.value = order.orderNo
  shipForm.logisticsCompany = ''
  shipForm.logisticsNo = ''
  shipDialogVisible.value = true
}

async function submitShip() {
  if (!shipForm.logisticsCompany.trim() || !shipForm.logisticsNo.trim()) {
    ElMessage.warning('请填写物流公司和物流单号')
    return
  }
  shipSaving.value = true
  try {
    await shipOrder(shipOrderNo.value, {
      logisticsCompany: shipForm.logisticsCompany.trim(),
      logisticsNo: shipForm.logisticsNo.trim(),
    })
    ElMessage.success('订单已发货')
    shipDialogVisible.value = false
    fetchOrders()
  } catch {
    // The request interceptor displays the error message.
  } finally {
    shipSaving.value = false
  }
}

async function cancelOrder(order) {
  try {
    await ElMessageBox.confirm(
      `确定取消订单 ${order.orderNo} 吗？取消后库存会自动回补。`,
      '取消订单',
      {
        type: 'warning',
        confirmButtonText: '取消订单',
        cancelButtonText: '再想想',
      },
    )
    await cancelAdminOrder(order.orderNo)
    ElMessage.success('订单已取消')
    fetchOrders()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(fetchOrders)
</script>

<template>
  <div class="admin-page">
    <header class="admin-page-head">
      <div>
        <p class="kicker">订单处理</p>
        <h2>订单与发货</h2>
        <p class="page-lede">查看订单、处理发货、取消异常订单，并跟踪状态流转。</p>
      </div>
    </header>

    <div class="admin-toolbar">
      <el-input
        v-model="orderNo"
        class="toolbar-search"
        placeholder="搜索订单号"
        :prefix-icon="Search"
        clearable
        @keyup.enter="search"
      />
      <el-input
        v-model="receiverPhone"
        class="toolbar-search"
        placeholder="收货人手机号"
        clearable
        @keyup.enter="search"
      />
      <el-select v-model="status" class="toolbar-select-sm" placeholder="全部状态" clearable>
        <el-option
          v-for="option in statusOptions"
          :key="option.value"
          :label="option.label"
          :value="option.value"
        />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        class="toolbar-date"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        range-separator="至"
      />
      <el-button @click="search">搜索</el-button>
      <el-button text @click="reset">重置</el-button>
    </div>

    <section class="admin-panel">
      <el-table
        v-loading="loading"
        :data="orders"
        row-key="orderNo"
        empty-text="暂无订单"
        class="order-table"
      >
        <el-table-column label="订单号" min-width="190">
          <template #default="{ row }">
            <router-link :to="`/admin/orders/${row.orderNo}`" class="order-link">
              {{ row.orderNo }}
            </router-link>
          </template>
        </el-table-column>
        <el-table-column label="收货人" width="150">
          <template #default="{ row }">
            <div class="receiver-cell">
              <strong>{{ row.receiver || '—' }}</strong>
              <span>{{ row.phone || '—' }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="商品" min-width="260">
          <template #default="{ row }">
            <div v-if="row.items?.length" class="order-product">
              <img :src="row.items[0].productImage || '/images/seed/p1.svg'" :alt="row.items[0].productName" />
              <div>
                <strong>{{ row.items[0].productName }}</strong>
                <span>共 {{ row.itemCount }} 件</span>
              </div>
            </div>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
        <el-table-column label="金额" width="120">
          <template #default="{ row }">
            <span class="price">¥ {{ Number(row.payAmount).toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="96">
          <template #default="{ row }">
            <OrderStatusTag :status="row.status" />
          </template>
        </el-table-column>
        <el-table-column prop="createTime" label="下单时间" width="180" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="router.push(`/admin/orders/${row.orderNo}`)"
            >
              详情
            </el-button>
            <el-button
              v-if="row.status === 1"
              link
              size="small"
              @click="openShip(row)"
            >
              发货
            </el-button>
            <el-button
              v-if="row.status === 0 || row.status === 1"
              link
              type="danger"
              size="small"
              @click="cancelOrder(row)"
            >
              取消
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <el-pagination
          background
          layout="total, prev, pager, next"
          :total="total"
          :page-size="pageSize"
          :current-page="pageNum"
          @current-change="handlePageChange"
        />
      </div>
    </section>

    <el-dialog v-model="shipDialogVisible" title="订单发货" width="420px">
      <p class="ship-order-no">订单号：{{ shipOrderNo }}</p>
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
.admin-page {
  max-width: 1320px;
}

.admin-page-head {
  margin-bottom: 26px;
}

.admin-page-head h2 {
  font-size: clamp(26px, 3vw, 36px);
}

.page-lede {
  margin: 10px 0 0;
  color: var(--ink-soft);
  font-size: 12px;
}

.admin-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  padding: 16px 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.toolbar-search {
  width: 190px;
}

.toolbar-select-sm {
  width: 130px;
}

.toolbar-date {
  width: 250px;
}

.admin-panel {
  margin-top: 20px;
  border: 1px solid var(--line);
  background: var(--white);
}

.order-table {
  --el-table-border-color: var(--line);
  --el-table-header-bg-color: var(--paper);
  --el-table-row-hover-bg-color: rgba(62, 90, 70, 0.04);
}

.order-table :deep(th.el-table__cell) {
  height: 44px;
  background: var(--paper);
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
}

.order-table :deep(td.el-table__cell) {
  padding: 12px 0;
}

.order-link {
  font-size: 11px;
  letter-spacing: 0.02em;
  font-variant-numeric: tabular-nums;
}

.order-link:hover {
  color: var(--forest);
}

.receiver-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.receiver-cell strong {
  font-size: 12px;
  font-weight: 600;
}

.receiver-cell span {
  color: var(--ink-soft);
  font-size: 10px;
}

.order-product {
  display: flex;
  align-items: center;
  gap: 10px;
}

.order-product img {
  width: 42px;
  height: 52px;
  object-fit: cover;
  border: 1px solid var(--line);
  background: var(--paper-deep);
}

.order-product div {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.order-product strong {
  overflow: hidden;
  font-size: 12px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.order-product span {
  color: var(--ink-soft);
  font-size: 10px;
}

.table-footer {
  display: flex;
  justify-content: flex-end;
  padding: 16px 20px;
  border-top: 1px solid var(--line);
}

.table-footer :deep(.el-pagination.is-background .el-pager li.is-active) {
  background: var(--forest);
}

.ship-order-no {
  margin: 0 0 18px;
  color: var(--ink-soft);
  font-size: 11px;
}

@media (max-width: 900px) {
  .toolbar-search,
  .toolbar-date {
    width: 100%;
  }

  .toolbar-select-sm {
    width: 100%;
  }
}
</style>
