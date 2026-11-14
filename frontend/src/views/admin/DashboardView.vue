<script setup>
import { computed, onMounted, ref } from 'vue'
import BaseChart from '@/components/BaseChart.vue'
import OrderStatusTag from '@/components/OrderStatusTag.vue'
import { getStatsOverview, getOrderStatusStats, getSalesTrend } from '@/api/adminStats'
import { getAdminOrders } from '@/api/adminOrder'
import { orderStatusLabel } from '@/utils/orderStatus'
import { formatMoney } from '@/utils/format'

const loading = ref(false)
const overview = ref({
  todaySales: 0,
  todayOrders: 0,
  pendingShipment: 0,
  userCount: 0,
  totalSales: 0,
})
const trend = ref([])
const statusStats = ref([])
const recentOrders = ref([])

const today = new Date()
const start = new Date(today)
start.setDate(today.getDate() - 29)

function localDate(date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

const todayLabel = localDate(today)

const statCells = computed(() => [
  { label: '今日销售额', value: `¥ ${formatMoney(overview.value.todaySales)}`, note: '含运费，已支付订单' },
  { label: '今日订单', value: String(overview.value.todayOrders ?? 0), note: '含待付款订单' },
  { label: '待发货', value: String(overview.value.pendingShipment ?? 0), note: '需要处理' },
  { label: '用户总数', value: String(overview.value.userCount ?? 0), note: '商城会员' },
  { label: '累计销售额', value: `¥ ${formatMoney(overview.value.totalSales)}`, note: '已支付订单' },
])

const hasStatusData = computed(() =>
  statusStats.value.some((item) => Number(item.orderCount) > 0),
)

const trendOption = computed(() => ({
  tooltip: {
    trigger: 'axis',
    backgroundColor: '#20241f',
    borderWidth: 0,
    textStyle: { color: '#f6f2e9', fontSize: 11 },
  },
  legend: {
    top: 0,
    right: 0,
    itemWidth: 10,
    itemHeight: 8,
    textStyle: { color: '#5c6258', fontSize: 10 },
  },
  grid: { left: 50, right: 42, top: 36, bottom: 30 },
  xAxis: {
    type: 'category',
    data: trend.value.map((item) => item.statDate.slice(5)),
    axisLine: { lineStyle: { color: '#d8d2c4' } },
    axisTick: { show: false },
    axisLabel: { color: '#5c6258', fontSize: 9 },
  },
  yAxis: [
    {
      type: 'value',
      name: '销售额',
      nameTextStyle: { color: '#5c6258', fontSize: 10 },
      axisLabel: { color: '#5c6258', fontSize: 9 },
      splitLine: { lineStyle: { color: '#ece5d7' } },
    },
    {
      type: 'value',
      name: '订单',
      nameTextStyle: { color: '#5c6258', fontSize: 10 },
      axisLabel: { color: '#5c6258', fontSize: 9 },
      splitLine: { show: false },
    },
  ],
  series: [
    {
      name: '销售额',
      type: 'line',
      smooth: true,
      symbol: 'none',
      data: trend.value.map((item) => Number(item.salesAmount)),
      lineStyle: { color: '#3e5a46', width: 2 },
      areaStyle: { color: 'rgba(62, 90, 70, 0.10)' },
      yAxisIndex: 0,
    },
    {
      name: '订单数',
      type: 'bar',
      data: trend.value.map((item) => item.orderCount),
      itemStyle: { color: 'rgba(232, 201, 106, 0.65)' },
      barWidth: '38%',
      yAxisIndex: 1,
    },
  ],
}))

const statusColors = {
  0: '#c98f8a',
  1: '#e8c96a',
  2: '#3e5a46',
  3: '#8a9a86',
  4: '#d8d2c4',
}

const statusOption = computed(() => ({
  tooltip: {
    trigger: 'item',
    backgroundColor: '#20241f',
    borderWidth: 0,
    textStyle: { color: '#f6f2e9', fontSize: 11 },
  },
  legend: {
    bottom: 0,
    left: 'center',
    itemWidth: 8,
    itemHeight: 8,
    textStyle: { color: '#5c6258', fontSize: 10 },
  },
  series: [
    {
      type: 'pie',
      radius: ['46%', '70%'],
      center: ['50%', '42%'],
      itemStyle: { borderColor: '#fffcf6', borderWidth: 2 },
      label: { show: false },
      data: statusStats.value
        .filter((item) => Number(item.orderCount) > 0)
        .map((item) => ({
          name: orderStatusLabel(item.status),
          value: Number(item.orderCount),
          itemStyle: { color: statusColors[item.status] || '#d8d2c4' },
        })),
    },
  ],
}))

async function fetchDashboard() {
  loading.value = true
  try {
    const [overviewData, trendData, statusData, ordersData] = await Promise.all([
      getStatsOverview(),
      getSalesTrend({
        granularity: 'day',
        startDate: localDate(start),
        endDate: todayLabel,
      }),
      getOrderStatusStats({ startDate: localDate(start), endDate: todayLabel }),
      getAdminOrders({ pageNum: 1, pageSize: 5 }),
    ])
    overview.value = overviewData
    trend.value = trendData
    statusStats.value = statusData
    recentOrders.value = ordersData.list || []
  } finally {
    loading.value = false
  }
}

onMounted(fetchDashboard)
</script>

<template>
  <div class="dashboard" v-loading="loading">
    <header class="dashboard-head">
      <div>
        <p class="kicker">运营概览</p>
        <h2>今天的生意怎么样</h2>
        <p class="dashboard-lede">
          数据来自真实订单。首次启动会自动生成 18 条演示订单，用于课程答辩展示。
        </p>
      </div>
      <span class="tag">{{ todayLabel }}</span>
    </header>

    <section class="stat-ledger" aria-label="核心指标">
      <div v-for="stat in statCells" :key="stat.label" class="stat-cell">
        <p class="stat-label">{{ stat.label }}</p>
        <p class="stat-value">{{ stat.value }}</p>
        <p class="stat-note">{{ stat.note }}</p>
      </div>
    </section>

    <div class="dashboard-grid">
      <section class="panel trend-panel">
        <div class="panel-head">
          <div>
            <p class="kicker">销售趋势</p>
            <h3>近 30 天销售额与订单量</h3>
          </div>
          <span class="panel-meta">按日统计</span>
        </div>
        <BaseChart :option="trendOption" height="300px" />
      </section>

      <section class="panel status-panel">
        <div class="panel-head">
          <div>
            <p class="kicker">订单状态</p>
            <h3>近 30 天分布</h3>
          </div>
          <span class="panel-meta">全部订单</span>
        </div>
        <BaseChart v-if="hasStatusData" :option="statusOption" height="280px" />
        <p v-else class="chart-empty">近 30 天还没有订单数据。</p>
      </section>
    </div>

    <section class="panel orders-panel">
      <div class="panel-head">
        <div>
          <p class="kicker">最新订单</p>
          <h3>最近 5 笔订单</h3>
        </div>
        <router-link to="/admin/orders" class="panel-link">查看全部订单</router-link>
      </div>

      <div class="table-scroll">
        <table class="orders-table">
          <thead>
            <tr>
              <th>订单号</th>
              <th>收货人</th>
              <th>金额</th>
              <th>状态</th>
              <th>下单时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="order in recentOrders" :key="order.orderNo">
              <td class="order-no">
                <router-link :to="`/admin/orders/${order.orderNo}`">
                  {{ order.orderNo }}
                </router-link>
              </td>
              <td>{{ order.receiver || '—' }}</td>
              <td class="price">¥ {{ formatMoney(order.payAmount) }}</td>
              <td><OrderStatusTag :status="order.status" /></td>
              <td class="muted">{{ order.createTime }}</td>
            </tr>
            <tr v-if="!recentOrders.length">
              <td colspan="5" class="empty-row">暂无订单</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.dashboard {
  max-width: 1240px;
}

.dashboard-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 26px;
}

.dashboard-head h2 {
  font-size: clamp(26px, 3vw, 36px);
}

.dashboard-lede {
  margin: 10px 0 0;
  color: var(--ink-soft);
  font-size: 12px;
}

.stat-ledger {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  border: 1px solid var(--line);
  background: var(--white);
}

.stat-cell {
  padding: 22px 20px;
  border-right: 1px solid var(--line);
}

.stat-cell:last-child {
  border-right: 0;
}

.stat-label {
  margin: 0;
  color: var(--ink-soft);
  font-size: 11px;
  letter-spacing: 0.04em;
}

.stat-value {
  margin: 10px 0 0;
  font-family: var(--font-serif);
  font-size: 26px;
  line-height: 1.1;
}

.stat-note {
  margin: 9px 0 0;
  color: var(--ink-soft);
  font-size: 10px;
}

.dashboard-grid {
  display: grid;
  grid-template-columns: 1.7fr 1fr;
  gap: 20px;
  margin-top: 20px;
}

.panel {
  padding: 24px;
  border: 1px solid var(--line);
  background: var(--white);
}

.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
}

.panel-head h3 {
  font-size: 21px;
}

.panel-meta {
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.04em;
}

.panel-link {
  padding-bottom: 2px;
  border-bottom: 1px solid var(--ink);
  color: var(--ink-soft);
  font-size: 11px;
}

.panel-link:hover {
  color: var(--ink);
}

.chart-empty {
  margin: 0;
  padding: 90px 0;
  color: var(--ink-soft);
  font-size: 12px;
  text-align: center;
}

.orders-panel {
  margin-top: 20px;
}

.table-scroll {
  overflow-x: auto;
}

.orders-table {
  width: 100%;
  margin-top: 18px;
  border-collapse: collapse;
  font-size: 12px;
}

.orders-table th {
  padding: 10px 12px;
  border-bottom: 1px solid var(--line);
  color: var(--ink-soft);
  font-weight: 500;
  text-align: left;
  white-space: nowrap;
}

.orders-table td {
  padding: 14px 12px;
  border-bottom: 1px solid rgba(216, 210, 196, 0.55);
  white-space: nowrap;
}

.orders-table tbody tr:last-child td {
  border-bottom: 0;
}

.order-no {
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.02em;
}

.order-no a:hover {
  color: var(--forest);
}

.empty-row {
  color: var(--ink-soft);
  text-align: center;
}

@media (max-width: 1100px) {
  .stat-ledger {
    grid-template-columns: repeat(2, 1fr);
  }

  .stat-cell {
    border-bottom: 1px solid var(--line);
  }

  .stat-cell:nth-child(2n) {
    border-right: 0;
  }

  .stat-cell:last-child {
    border-bottom: 0;
  }

  .dashboard-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .dashboard-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .stat-ledger {
    grid-template-columns: 1fr;
  }

  .stat-cell {
    border-right: 0;
  }
}
</style>
