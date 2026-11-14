export const ORDER_STATUS_OPTIONS = [
  { value: null, label: '全部订单' },
  { value: 0, label: '待付款' },
  { value: 1, label: '待发货' },
  { value: 2, label: '待收货' },
  { value: 3, label: '已完成' },
  { value: 4, label: '已取消' },
]

const STATUS_LABELS = {
  0: '待付款',
  1: '待发货',
  2: '待收货',
  3: '已完成',
  4: '已取消',
}

export function orderStatusLabel(status) {
  return STATUS_LABELS[status] ?? '未知状态'
}

export function orderStatusClass(status) {
  return `status-${status}`
}
