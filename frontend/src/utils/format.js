const COLOR_HEX = {
  黑色: '#20241f',
  白色: '#f6f2e9',
  浅蓝: '#a9c3cf',
  蓝色: '#5b7d9a',
  藏青: '#334155',
  碎花: '#c98f8a',
  卡其: '#b7a489',
  灰色: '#a9adaf',
  粉色: '#e8b4b8',
  黄色: '#e8c96a',
  红色: '#b76e6e',
  绿色: '#6e8b74',
  米色: '#e6dccb',
  咖啡: '#7a5c4a',
}

export function colorHex(name) {
  return COLOR_HEX[name] || '#d8d2c4'
}

export function formatMoney(value) {
  return Number(value || 0).toFixed(2)
}

export function formatPriceRange(minPrice, maxPrice) {
  const min = Number(minPrice ?? 0)
  const max = Number(maxPrice ?? min)
  return min === max ? String(min) : `${min} – ${max}`
}

export function toProductCard(product) {
  return {
    id: product.id,
    name: product.name,
    subtitle: product.subtitle || '',
    category: product.categoryName || '未分类',
    minPrice: Number(product.minPrice ?? 0),
    maxPrice: Number(product.maxPrice ?? 0),
    priceText: formatPriceRange(product.minPrice, product.maxPrice),
    image: product.mainImage || '/images/seed/p1.svg',
    colors: (product.colors || []).map(colorHex),
    badge: product.sales > 0 ? '热卖' : '',
  }
}
