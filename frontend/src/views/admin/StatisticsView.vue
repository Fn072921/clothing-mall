<script setup>
import { computed, onMounted, ref } from 'vue'
import BaseChart from '@/components/BaseChart.vue'
import {
  getCategorySales,
  getOrderStatusStats,
  getSalesTrend,
  getTopProducts,
} from '@/api/adminStats'
import { orderStatusLabel } from '@/utils/orderStatus'
import { formatMoney } from '@/utils/format'

const loading = ref(false)
const granularity = ref('day')

const today = new Date()
const start = new Date(today)
start.setDate(today.getDate() - 29)

function localDate(date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

const dateRange = ref([localDate(start), localDate(today)])
const trend = ref([])
const categorySales = ref([])
const topProducts = ref([])
const statusStats = ref([])

const trendLabels = computed(() =>
  trend.value.map((item) =>
    granularity.value === 'month' ? item.statDate : item.statDate.slice(5),
  ),
)

const totalSalesInRange = computed(() =>
  trend.value.reduce((total, item) => total + Number(item.salesAmount || 0), 0),
)

const totalOrdersInRange = computed(() =>
  trend.value.reduce((total, item) => total + Number(item.orderCount || 0), 0),
)

const hasStatusData = computed(() =>
  statusStats.value.some((item) => Number(item.orderCount) > 0),
)

const hasCategoryData = computed(() => categorySales.value.length > 0)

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
  grid: { left: 52, right: 42, top: 36, bottom: 30 },
  xAxis: {
    type: 'category',
    data: trendLabels.value,
    axisLine: { lineStyle: { color: '#d8d2c4' } },
    axisTick: { show: false },
    axisLabel: { color: '#5c6258', fontSize: 9, interval: 'auto' },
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

const categoryOption = computed(() => ({
  tooltip: {
    trigger: 'axis',
    axisPointer: { type: 'shadow' },
    backgroundColor: '#20241f',
    borderWidth: 0,
    textStyle: { color: '#f6f2e9', fontSize: 11 },
    valueFormatter: (value) => `¥ ${formatMoney(value)}`,
  },
  grid: { left: 90, right: 30, top: 20, bottom: 24 },
  xAxis: {
    type: 'value',
    axisLabel: { color: '#5c6258', fontSize: 9 },
    splitLine: { lineStyle: { color: '#ece5d7' } },
  },
  yAxis: {
    type: 'category',
    data: categorySales.value.map((item) => item.categoryName || '未分类'),
    axisLine: { lineStyle: { color: '#d8d2c4' } },
    axisTick: { show: false },
    axisLabel: { color: '#5c6258', fontSize: 10 },
  },
  series: [
    {
      name: '销售额',
      type: 'bar',
      data: categorySales.value.map((item) => Number(item.salesAmount)),
      itemStyle: { color: '#3e5a46' },
      barWidth: '52%',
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

async function fetchStats() {
  loading.value = true
  try {
    const params = {
      startDate: dateRange.value?.[0],
      endDate: dateRange.value?.[1],
    }
    const [trendData, categoryData, topData, statusData] = await Promise.all([
      getSalesTrend({ granularity: granularity.value, ...params }),
      getCategorySales(params),
      getTopProducts({ limit: 8, ...params }),
      getOrderStatusStats(params),
    ])
    trend.value = trendData
    categorySales.value = categoryData
    topProducts.value = topData
    statusStats.value = statusData
  } finally {
    loading.value = false
  }
}

onMounted(fetchStats)
</script>

<template>
  <div class="stats-page" v-loading="loading">
    <header class="stats-head">
      <div>
        <p class="kicker">销售分析</p>
        <h2>销售趋势与品类表现</h2>
        <p class="stats-lede">统计口径：已支付、已发货、已完成的订单。</p>
      </div>
      <div class="stats-head-tags">
        <span class="tag">销售额 ¥ {{ formatMoney(totalSalesInRange) }}</span>
        <span class="tag">订单 {{ totalOrdersInRange }}</span>
      </div>
    </header>

    <div class="stats-toolbar">
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        range-separator="至"
        class="stats-date"
        :clearable="false"
        @change="fetchStats"
      />
      <el-radio-group v-model="granularity" @change="fetchStats">
        <el-radio-button value="day">按日</el-radio-button>
        <el-radio-button value="month">按月</el-radio-button>
      </el-radio-group>
      <el-button @click="fetchStats">刷新数据</el-button>
    </div>

    <section class="stats-panel trend-panel">
      <div class="panel-head">
        <div>
          <p class="kicker">销售趋势</p>
          <h3>{{ granularity === 'month' ? '按月销售额' : '按日销售额' }}</h3>
        </div>
        <span class="panel-meta">
          {{ dateRange?.[0] }} 至 {{ dateRange?.[1] }}
        </span>
      </div>
      <BaseChart :option="trendOption" height="340px" />
    </section>

    <div class="stats-grid">
      <section class="stats-panel">
        <div class="panel-head">
          <div>
            <p class="kicker">品类表现</p>
            <h3>各品类销售额</h3>
          </div>
          <span class="panel-meta">按销售额排序</span>
        </div>
        <BaseChart v-if="hasCategoryData" :option="categoryOption" height="300px" />
        <p v-else class="chart-empty">当前时间范围内还没有品类销售数据。</p>
      </section>

      <section class="stats-panel">
        <div class="panel-head">
          <div>
            <p class="kicker">订单状态</p>
            <h3>订单状态分布</h3>
          </div>
          <span class="panel-meta">含全部状态</span>
        </div>
        <BaseChart v-if="hasStatusData" :option="statusOption" height="300px" />
        <p v-else class="chart-empty">当前时间范围内还没有订单。</p>
      </section>
    </div>

    <section class="stats-panel top-panel">
      <div class="panel-head">
        <div>
          <p class="kicker">热销商品</p>
          <h3>销量 Top 8</h3>
        </div>
        <span class="panel-meta">按销量排序</span>
      </div>

      <div class="table-scroll">
        <table class="top-table">
          <thead>
            <tr>
              <th>排名</th>
              <th>商品</th>
              <th>销量</th>
              <th>销售额</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(product, index) in topProducts" :key="product.productId">
              <td class="rank">{{ String(index + 1).padStart(2, '0') }}</td>
              <td>{{ product.productName }}</td>
              <td class="price">{{ product.salesQuantity }} 件</td>
              <td class="price">¥ {{ formatMoney(product.salesAmount) }}</td>
            </tr>
            <tr v-if="!topProducts.length">
              <td colspan="4" class="empty-row">暂无热销商品数据</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.stats-page {
  max-width: 1240px;
}

.stats-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 22px;
}

.stats-head h2 {
  font-size: clamp(26px, 3vw, 36px);
}

.stats-lede {
  margin: 10px 0 0;
  color: var(--ink-soft);
  font-size: 12px;
}

.stats-head-tags {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.stats-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 16px 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.stats-date {
  width: 270px;
}

.stats-panel {
  padding: 24px;
  border: 1px solid var(--line);
  background: var(--white);
}

.trend-panel {
  margin-top: 20px;
}

.stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-top: 20px;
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

.chart-empty {
  margin: 0;
  padding: 80px 0;
  color: var(--ink-soft);
  font-size: 12px;
  text-align: center;
}

.top-panel {
  margin-top: 20px;
}

.table-scroll {
  overflow-x: auto;
}

.top-table {
  width: 100%;
  margin-top: 18px;
  border-collapse: collapse;
  font-size: 12px;
}

.top-table th {
  padding: 10px 12px;
  border-bottom: 1px solid var(--line);
  color: var(--ink-soft);
  font-weight: 500;
  text-align: left;
  white-space: nowrap;
}

.top-table td {
  padding: 13px 12px;
  border-bottom: 1px solid rgba(216, 210, 196, 0.55);
  white-space: nowrap;
}

.top-table tbody tr:last-child td {
  border-bottom: 0;
}

.rank {
  color: var(--butter);
  font-family: var(--font-serif);
  font-size: 16px;
}

.empty-row {
  color: var(--ink-soft);
  text-align: center;
}

@media (max-width: 980px) {
  .stats-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .stats-date {
    width: 100%;
  }
}
</style>
