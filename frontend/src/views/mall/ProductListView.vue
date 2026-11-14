<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Search } from '@element-plus/icons-vue'
import ProductCard from '@/components/ProductCard.vue'
import { demoProducts } from '@/data/demoProducts'
import { getProducts } from '@/api/product'
import { toProductCard } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const keyword = ref(route.query.keyword || '')
const sort = ref(route.query.sortBy || 'default')
const pageNum = ref(1)
const pageSize = ref(9)
const products = ref([])
const total = ref(0)
const loading = ref(false)

const categories = [
  { id: 0, name: '全部' },
  { id: 1, name: '男装' },
  { id: 2, name: '女装' },
  { id: 3, name: '童装' },
]

const activeCategory = computed(() => Number(route.query.categoryId) || 0)
const activeKeyword = computed(() => String(route.query.keyword || '').trim())
const pageLabel = computed(() => {
  const category = categories.find((item) => item.id === activeCategory.value)
  return category && category.id ? category.name : '全部商品'
})

watch(
  () => route.query.keyword,
  (value) => {
    keyword.value = value || ''
  },
)

watch(
  () => [route.query.keyword, route.query.categoryId, sort.value],
  () => {
    pageNum.value = 1
    fetchProducts()
  },
)

async function fetchProducts() {
  loading.value = true
  try {
    const params = {
      pageNum: pageNum.value,
      pageSize: pageSize.value,
      sortBy: sort.value,
    }
    if (activeKeyword.value) {
      params.keyword = activeKeyword.value
    }
    if (activeCategory.value) {
      params.categoryId = activeCategory.value
    }

    const data = await getProducts(params)
    products.value = (data.list || []).map(toProductCard)
    total.value = data.total || 0
  } catch {
    const fallback = filterDemoProducts()
    total.value = fallback.length
    products.value = fallback.slice(
      (pageNum.value - 1) * pageSize.value,
      pageNum.value * pageSize.value,
    )
  } finally {
    loading.value = false
  }
}

function filterDemoProducts() {
  let list = [...demoProducts]
  if (activeCategory.value) {
    list = list.filter((product) => product.topCategoryId === activeCategory.value)
  }
  if (activeKeyword.value) {
    const query = activeKeyword.value.toLowerCase()
    list = list.filter((product) =>
      [product.name, product.subtitle, product.category].some((text) =>
        text.toLowerCase().includes(query),
      ),
    )
  }
  switch (sort.value) {
    case 'priceAsc':
      list.sort((a, b) => a.minPrice - b.minPrice)
      break
    case 'priceDesc':
      list.sort((a, b) => b.minPrice - a.minPrice)
      break
    case 'newest':
      list.sort((a, b) => b.id - a.id)
      break
    default:
      break
  }
  return list
}

function updateQuery(patch) {
  const query = { ...route.query, ...patch }
  Object.keys(query).forEach((key) => {
    if (query[key] === undefined || query[key] === '') {
      delete query[key]
    }
  })
  router.push({ path: '/products', query })
}

function applySearch() {
  updateQuery({ keyword: keyword.value.trim() || undefined })
}

function selectCategory(id) {
  updateQuery({ categoryId: id || undefined })
}

function handlePageChange(page) {
  pageNum.value = page
  fetchProducts()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function resetFilters() {
  keyword.value = ''
  sort.value = 'default'
  router.push('/products')
}

onMounted(fetchProducts)
</script>

<template>
  <section class="container product-list-page">
    <header class="list-head">
      <p class="kicker">衣序 · {{ pageLabel }}</p>
      <h1>找到适合你的那一件</h1>
      <p class="list-lede">
        从基础款到当季新品，按品类和价格筛选，慢慢挑一件能穿很久的衣服。
      </p>
    </header>

    <div class="filter-bar">
      <el-input
        v-model="keyword"
        class="filter-search"
        placeholder="搜索商品名称、品类"
        :prefix-icon="Search"
        clearable
        @keyup.enter="applySearch"
      />
      <button class="search-submit" type="button" @click="applySearch">搜索</button>

      <div class="category-filter" role="group" aria-label="按分类筛选">
        <button
          v-for="category in categories"
          :key="category.id"
          type="button"
          class="category-button"
          :class="{ active: activeCategory === category.id }"
          @click="selectCategory(category.id)"
        >
          {{ category.name }}
        </button>
      </div>

      <el-select v-model="sort" class="sort-select" size="default" aria-label="排序方式">
        <el-option label="默认排序" value="default" />
        <el-option label="销量优先" value="sales" />
        <el-option label="价格从低到高" value="priceAsc" />
        <el-option label="价格从高到低" value="priceDesc" />
        <el-option label="最新上架" value="newest" />
      </el-select>
    </div>

    <div class="result-meta">
      <span>共 {{ total }} 件商品</span>
      <span v-if="activeKeyword">关键词：{{ activeKeyword }}</span>
    </div>

    <div v-if="products.length" class="product-grid" v-loading="loading">
      <ProductCard v-for="product in products" :key="product.id" :product="product" />
    </div>

    <div v-else class="empty-state">
      <p class="empty-mark">没有找到相关商品</p>
      <p>换一个关键词，或者看看全部商品。</p>
      <el-button @click="resetFilters">查看全部商品</el-button>
    </div>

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
  </section>
</template>

<style scoped>
.product-list-page {
  padding: 56px 0 20px;
}

.list-head h1 {
  font-size: clamp(36px, 4.4vw, 56px);
}

.list-lede {
  max-width: 520px;
  margin: 16px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.9;
}

.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 40px;
  padding: 18px 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.filter-search {
  width: 250px;
}

.search-submit {
  height: 32px;
  padding: 0 14px;
  border: 1px solid var(--forest);
  background: var(--forest);
  color: var(--paper);
  font-size: 12px;
  cursor: pointer;
}

.category-filter {
  display: flex;
  gap: 4px;
  margin-left: 12px;
}

.category-button {
  padding: 7px 12px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--ink-soft);
  font-size: 12px;
  cursor: pointer;
  transition:
    border-color 200ms ease,
    color 200ms ease,
    background-color 200ms ease;
}

.category-button:hover {
  color: var(--ink);
}

.category-button.active {
  border-color: var(--line);
  background: var(--white);
  color: var(--ink);
}

.sort-select {
  width: 160px;
  margin-left: auto;
}

.result-meta {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 18px 0;
  color: var(--ink-soft);
  font-size: 11px;
  letter-spacing: 0.04em;
}

.product-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 36px 24px;
  padding-top: 12px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 88px 0 72px;
  border-top: 1px solid var(--line);
  text-align: center;
}

.empty-mark {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 30px;
}

.empty-state p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

.pagination-row {
  display: flex;
  justify-content: center;
  padding: 48px 0 12px;
}

.pagination-row :deep(.el-pagination.is-background .el-pager li.is-active) {
  background: var(--forest);
}

@media (max-width: 980px) {
  .filter-bar {
    flex-wrap: wrap;
  }

  .filter-search {
    flex: 1;
    min-width: 220px;
  }

  .category-filter {
    order: 3;
    width: 100%;
    margin-left: 0;
  }

  .sort-select {
    margin-left: 0;
  }

  .product-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 560px) {
  .product-list-page {
    padding-top: 36px;
  }

  .filter-search {
    width: 100%;
    flex-basis: 100%;
  }

  .sort-select {
    width: 100%;
  }

  .product-grid {
    grid-template-columns: 1fr;
  }
}
</style>
