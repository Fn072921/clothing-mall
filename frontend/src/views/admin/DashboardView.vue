<script setup>
const stats = [
  { label: '今日销售额', value: '¥ 12,860', note: '较昨日 +18.4%', tone: 'up' },
  { label: '今日订单', value: '34', note: '较昨日 +6 单', tone: 'up' },
  { label: '待发货', value: '8', note: '需要处理', tone: 'warn' },
  { label: '用户总数', value: '126', note: '本周新增 12', tone: 'up' },
  { label: '累计销售额', value: '¥ 98,420', note: '自 2026-01 起', tone: 'neutral' },
]

const statusBars = [
  { label: '待付款', count: 4, percent: 12, color: '#c98f8a' },
  { label: '待发货', count: 8, percent: 24, color: '#e8c96a' },
  { label: '待收货', count: 11, percent: 32, color: '#3e5a46' },
  { label: '已完成', count: 9, percent: 27, color: '#8a9a86' },
  { label: '已取消', count: 2, percent: 5, color: '#d8d2c4' },
]

const recentOrders = [
  { orderNo: '202611140001', customer: '林小满', amount: '¥ 328.00', status: '待发货', tone: 'paid', time: '今天 10:24' },
  { orderNo: '202611140002', customer: '周予安', amount: '¥ 139.00', status: '待付款', tone: 'pending', time: '今天 10:08' },
  { orderNo: '202611130018', customer: '陈一川', amount: '¥ 518.00', status: '待收货', tone: 'shipped', time: '昨天 19:42' },
  { orderNo: '202611130017', customer: '苏晚晴', amount: '¥ 199.00', status: '已完成', tone: 'done', time: '昨天 16:15' },
  { orderNo: '202611130016', customer: '许知夏', amount: '¥ 89.00', status: '已取消', tone: 'cancelled', time: '昨天 14:03' },
]
</script>

<template>
  <div class="dashboard">
    <header class="dashboard-head">
      <div>
        <p class="kicker">运营概览</p>
        <h2>今天的生意怎么样</h2>
        <p class="dashboard-lede">数据每 5 分钟更新一次，当前展示的是演示数据。</p>
      </div>
      <span class="tag">2026-11-14 · 周六</span>
    </header>

    <section class="stat-ledger" aria-label="核心指标">
      <div v-for="stat in stats" :key="stat.label" class="stat-cell">
        <p class="stat-label">{{ stat.label }}</p>
        <p class="stat-value">{{ stat.value }}</p>
        <p class="stat-note" :class="stat.tone">{{ stat.note }}</p>
      </div>
    </section>

    <div class="dashboard-grid">
      <section class="panel trend-panel">
        <div class="panel-head">
          <div>
            <p class="kicker">销售趋势</p>
            <h3>近 30 天销售额</h3>
          </div>
          <span class="panel-meta">单位：元</span>
        </div>

        <svg class="trend-chart" viewBox="0 0 680 250" role="img" aria-label="近 30 天销售额趋势">
          <defs>
            <linearGradient id="trend-fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#3e5a46" stop-opacity="0.24" />
              <stop offset="100%" stop-color="#3e5a46" stop-opacity="0" />
            </linearGradient>
          </defs>
          <g stroke="#e4ddcf" stroke-width="1">
            <line x1="0" y1="30" x2="680" y2="30" />
            <line x1="0" y1="80" x2="680" y2="80" />
            <line x1="0" y1="130" x2="680" y2="130" />
            <line x1="0" y1="180" x2="680" y2="180" />
            <line x1="0" y1="230" x2="680" y2="230" />
          </g>
          <g fill="#8d9389" font-size="10" font-family="PingFang SC, Microsoft YaHei, sans-serif">
            <text x="2" y="24">15k</text>
            <text x="2" y="74">10k</text>
            <text x="2" y="124">5k</text>
            <text x="2" y="174">0</text>
          </g>
          <path
            d="M0 196 L40 178 L80 186 L120 152 L160 163 L200 132 L240 146 L280 112 L320 122 L360 96 L400 106 L440 82 L480 94 L520 68 L560 78 L600 52 L640 62 L680 38 L680 230 L0 230 Z"
            fill="url(#trend-fill)"
          />
          <polyline
            points="0,196 40,178 80,186 120,152 160,163 200,132 240,146 280,112 320,122 360,96 400,106 440,82 480,94 520,68 560,78 600,52 640,62 680,38"
            fill="none"
            stroke="#3e5a46"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            vector-effect="non-scaling-stroke"
          />
          <circle cx="680" cy="38" r="4" fill="#e8c96a" stroke="#3e5a46" stroke-width="1.5" />
          <g fill="#8d9389" font-size="10" font-family="PingFang SC, Microsoft YaHei, sans-serif">
            <text x="0" y="248">10-16</text>
            <text x="160" y="248">10-23</text>
            <text x="320" y="248">10-30</text>
            <text x="480" y="248">11-06</text>
            <text x="640" y="248">11-13</text>
          </g>
        </svg>
      </section>

      <section class="panel status-panel">
        <div class="panel-head">
          <div>
            <p class="kicker">订单状态</p>
            <h3>今天要处理什么</h3>
          </div>
          <span class="panel-meta">共 34 单</span>
        </div>
        <div class="status-list">
          <div v-for="bar in statusBars" :key="bar.label" class="status-row">
            <div class="status-row-head">
              <span>{{ bar.label }}</span>
              <strong class="price">{{ bar.count }}</strong>
            </div>
            <div class="status-track">
              <span :style="{ width: `${bar.percent}%`, backgroundColor: bar.color }"></span>
            </div>
          </div>
        </div>
        <p class="status-note">待发货订单建议在 24 小时内处理，避免影响店铺评分。</p>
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
              <th>客户</th>
              <th>金额</th>
              <th>状态</th>
              <th>下单时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="order in recentOrders" :key="order.orderNo">
              <td class="order-no">{{ order.orderNo }}</td>
              <td>{{ order.customer }}</td>
              <td class="price">{{ order.amount }}</td>
              <td>
                <span class="status-tag" :class="order.tone">{{ order.status }}</span>
              </td>
              <td class="muted">{{ order.time }}</td>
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
  font-size: 28px;
  line-height: 1.1;
}

.stat-note {
  margin: 9px 0 0;
  color: var(--ink-soft);
  font-size: 10px;
}

.stat-note.up {
  color: var(--forest);
}

.stat-note.warn {
  color: #a16b3a;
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

.trend-chart {
  display: block;
  width: 100%;
  height: auto;
  margin-top: 18px;
}

.status-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-top: 28px;
}

.status-row-head {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 7px;
  color: var(--ink-soft);
  font-size: 11px;
}

.status-row-head strong {
  color: var(--ink);
  font-weight: 600;
}

.status-track {
  height: 4px;
  background: var(--paper-deep);
}

.status-track span {
  display: block;
  height: 100%;
}

.status-note {
  margin: 28px 0 0;
  padding-top: 16px;
  border-top: 1px dashed var(--line);
  color: var(--ink-soft);
  font-size: 10px;
  line-height: 1.8;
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

.status-tag {
  display: inline-block;
  padding: 3px 8px;
  border: 1px solid var(--line);
  font-size: 10px;
}

.status-tag.pending {
  border-color: rgba(201, 143, 138, 0.5);
  background: rgba(201, 143, 138, 0.1);
  color: #8f5f5b;
}

.status-tag.paid {
  border-color: rgba(232, 201, 106, 0.6);
  background: rgba(232, 201, 106, 0.16);
  color: #7d6424;
}

.status-tag.shipped {
  border-color: rgba(62, 90, 70, 0.4);
  background: rgba(62, 90, 70, 0.08);
  color: var(--forest);
}

.status-tag.done {
  border-color: rgba(138, 154, 134, 0.5);
  background: rgba(138, 154, 134, 0.12);
  color: #52654a;
}

.status-tag.cancelled {
  color: var(--ink-soft);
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
