<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { deleteProduct, getAdminProducts, updateProductStatus } from '@/api/product'
import { getAdminCategoryTree } from '@/api/category'
import { formatPriceRange } from '@/utils/format'

const router = useRouter()
const loading = ref(false)
const products = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const categoryId = ref(null)
const status = ref(null)
const categoryOptions = ref([])

const cascaderProps = {
  value: 'id',
  label: 'name',
  children: 'children',
  emitPath: false,
  checkStrictly: true,
}

async function fetchCategories() {
  try {
    categoryOptions.value = await getAdminCategoryTree()
  } catch {
    categoryOptions.value = []
  }
}

async function fetchProducts() {
  loading.value = true
  try {
    const params = { pageNum: pageNum.value, pageSize: pageSize.value }
    if (keyword.value.trim()) {
      params.keyword = keyword.value.trim()
    }
    if (categoryId.value) {
      params.categoryId = categoryId.value
    }
    if (status.value !== null && status.value !== '') {
      params.status = status.value
    }
    const data = await getAdminProducts(params)
    products.value = data.list || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function applyFilters() {
  pageNum.value = 1
  fetchProducts()
}

function resetFilters() {
  keyword.value = ''
  categoryId.value = null
  status.value = null
  pageNum.value = 1
  fetchProducts()
}

function handlePageChange(page) {
  pageNum.value = page
  fetchProducts()
}

async function toggleStatus(row) {
  const next = row.status === 1 ? 0 : 1
  try {
    await updateProductStatus(row.id, next)
    ElMessage.success(next === 1 ? '商品已上架' : '商品已下架')
    fetchProducts()
  } catch {
    // The request interceptor displays the error message.
  }
}

async function removeProduct(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除「${row.name}」吗？删除后商城不再展示。`,
      '删除商品',
      {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
      },
    )
    await deleteProduct(row.id)
    ElMessage.success('商品已删除')
    fetchProducts()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(() => {
  fetchCategories()
  fetchProducts()
})
</script>

<template>
  <div class="admin-page">
    <header class="admin-page-head">
      <div>
        <p class="kicker">商品目录</p>
        <h2>商品与 SKU</h2>
        <p class="page-lede">维护服装 SPU、颜色、尺码，以及每个 SKU 的价格和库存。</p>
      </div>
      <el-button type="primary" @click="router.push('/admin/products/create')">新建商品</el-button>
    </header>

    <div class="admin-toolbar">
      <el-input
        v-model="keyword"
        class="toolbar-search"
        placeholder="搜索商品名称"
        :prefix-icon="Search"
        clearable
        @keyup.enter="applyFilters"
      />
      <el-cascader
        v-model="categoryId"
        class="toolbar-select"
        :options="categoryOptions"
        :props="cascaderProps"
        placeholder="全部分类"
        clearable
      />
      <el-select v-model="status" class="toolbar-select-sm" placeholder="全部状态" clearable>
        <el-option label="上架" :value="1" />
        <el-option label="下架" :value="0" />
      </el-select>
      <el-button @click="applyFilters">搜索</el-button>
      <el-button text @click="resetFilters">重置</el-button>
    </div>

    <section class="admin-panel">
      <el-table
        v-loading="loading"
        :data="products"
        row-key="id"
        empty-text="暂无商品"
        class="product-table"
      >
        <el-table-column label="商品" min-width="260">
          <template #default="{ row }">
            <div class="product-cell">
              <el-image :src="row.mainImage" fit="cover" class="product-thumb">
                <template #error>
                  <div class="thumb-fallback">衣</div>
                </template>
              </el-image>
              <div class="product-text">
                <strong>{{ row.name }}</strong>
                <span>{{ row.subtitle || '暂无副标题' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="categoryName" label="分类" width="110" />
        <el-table-column label="价格区间" width="130">
          <template #default="{ row }">
            <span class="price">¥ {{ formatPriceRange(row.minPrice, row.maxPrice) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="totalStock" label="总库存" width="90" />
        <el-table-column prop="sales" label="销量" width="80" />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'" effect="plain" size="small">
              {{ row.status === 1 ? '上架' : '下架' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="190" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="router.push(`/admin/products/${row.id}/edit`)">
              编辑
            </el-button>
            <el-button link size="small" @click="toggleStatus(row)">
              {{ row.status === 1 ? '下架' : '上架' }}
            </el-button>
            <el-button link type="danger" size="small" @click="removeProduct(row)">删除</el-button>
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
  </div>
</template>

<style scoped>
.admin-page {
  max-width: 1240px;
}

.admin-page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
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
  width: 240px;
}

.toolbar-select {
  width: 220px;
}

.toolbar-select-sm {
  width: 130px;
}

.admin-panel {
  margin-top: 20px;
  border: 1px solid var(--line);
  background: var(--white);
}

.product-table {
  --el-table-border-color: var(--line);
  --el-table-header-bg-color: var(--paper);
  --el-table-row-hover-bg-color: rgba(62, 90, 70, 0.04);
}

.product-table :deep(th.el-table__cell) {
  height: 44px;
  background: var(--paper);
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
}

.product-table :deep(td.el-table__cell) {
  padding: 10px 0;
}

.product-cell {
  display: flex;
  align-items: center;
  gap: 12px;
}

.product-thumb {
  width: 52px;
  height: 66px;
  flex: 0 0 auto;
  background: var(--paper-deep);
}

.thumb-fallback {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  color: var(--ink-soft);
  font-family: var(--font-serif);
}

.product-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.product-text strong {
  font-size: 13px;
  font-weight: 600;
}

.product-text span {
  overflow: hidden;
  color: var(--ink-soft);
  font-size: 11px;
  text-overflow: ellipsis;
  white-space: nowrap;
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

@media (max-width: 760px) {
  .admin-page-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .toolbar-search,
  .toolbar-select {
    width: 100%;
  }
}
</style>
