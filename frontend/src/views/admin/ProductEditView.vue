<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import ImageUpload from '@/components/ImageUpload.vue'
import { getAdminCategoryTree } from '@/api/category'
import {
  batchSaveSkus,
  createProduct,
  getAdminProduct,
  updateProduct,
} from '@/api/product'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => Boolean(route.params.id))
const productId = computed(() => route.params.id)

const loading = ref(false)
const saving = ref(false)
const activeTab = ref('basic')
const categoryOptions = ref([])
const formRef = ref()

const form = reactive({
  categoryId: null,
  name: '',
  subtitle: '',
  mainImage: '',
  detail: '',
  status: 1,
  sort: 0,
})

const formRules = {
  categoryId: [{ required: true, message: '请选择商品分类', trigger: 'change' }],
  name: [{ required: true, message: '请输入商品名称', trigger: 'blur' }],
}

const cascaderProps = {
  value: 'id',
  label: 'name',
  children: 'children',
  emitPath: false,
  checkStrictly: true,
}

const createColors = ref([{ name: '黑色' }, { name: '白色' }])
const createSizes = ref([{ name: 'S' }, { name: 'M' }, { name: 'L' }])
const createSkus = ref([])

const editColors = ref([])
const editSizes = ref([])
const editSkus = ref([])

const modeTitle = computed(() => (isEdit.value ? '编辑商品' : '新建商品'))

function buildDefaultSku(colorIndex, sizeIndex) {
  return {
    colorIndex,
    sizeIndex,
    skuCode: `SKU-${String(colorIndex + 1).padStart(2, '0')}-${String(sizeIndex + 1).padStart(2, '0')}`,
    price: 99,
    stock: 10,
    status: 1,
  }
}

function rebuildCreateSkus() {
  const next = []
  createColors.value.forEach((color, colorIndex) => {
    createSizes.value.forEach((size, sizeIndex) => {
      const existing = createSkus.value.find(
        (sku) => sku.colorIndex === colorIndex && sku.sizeIndex === sizeIndex,
      )
      next.push(existing || buildDefaultSku(colorIndex, sizeIndex))
    })
  })
  createSkus.value = next
}

watch([createColors, createSizes], rebuildCreateSkus, { deep: true })

function addCreateColor() {
  createColors.value.push({ name: '' })
}

function removeCreateColor(index) {
  if (createColors.value.length <= 1) {
    ElMessage.warning('至少保留一个颜色')
    return
  }
  createColors.value.splice(index, 1)
}

function addCreateSize() {
  createSizes.value.push({ name: '' })
}

function removeCreateSize(index) {
  if (createSizes.value.length <= 1) {
    ElMessage.warning('至少保留一个尺码')
    return
  }
  createSizes.value.splice(index, 1)
}

async function fetchCategories() {
  try {
    categoryOptions.value = await getAdminCategoryTree()
  } catch {
    categoryOptions.value = []
  }
}

async function fetchProduct() {
  if (!isEdit.value) {
    return
  }
  loading.value = true
  try {
    const data = await getAdminProduct(productId.value)
    form.categoryId = data.categoryId
    form.name = data.name
    form.subtitle = data.subtitle || ''
    form.mainImage = data.mainImage || ''
    form.detail = data.detail || ''
    form.status = data.status ?? 1
    form.sort = data.sort ?? 0

    editColors.value = data.colors || []
    editSizes.value = data.sizes || []
    editSkus.value = (data.skus || []).map((sku) => ({
      id: sku.id,
      colorId: sku.colorId,
      sizeId: sku.sizeId,
      colorName: (data.colors || []).find((color) => color.id === sku.colorId)?.name || '',
      sizeName: (data.sizes || []).find((size) => size.id === sku.sizeId)?.name || '',
      skuCode: sku.skuCode,
      price: Number(sku.price),
      stock: sku.stock,
      status: sku.status,
    }))
  } catch {
    // The request interceptor displays the error message.
  } finally {
    loading.value = false
  }
}

function validateSkuRows(rows) {
  for (const sku of rows) {
    if (!sku.skuCode?.trim()) {
      ElMessage.warning('请填写所有 SKU 编码')
      return false
    }
    if (Number(sku.price) <= 0) {
      ElMessage.warning('SKU 价格必须大于 0')
      return false
    }
    if (Number(sku.stock) < 0) {
      ElMessage.warning('SKU 库存不能为负数')
      return false
    }
  }
  return true
}

async function saveCreate() {
  const colors = createColors.value.map((color, index) => ({
    name: color.name.trim(),
    sort: index + 1,
  }))
  const sizes = createSizes.value.map((size, index) => ({
    name: size.name.trim(),
    sort: index + 1,
  }))

  if (colors.some((color) => !color.name)) {
    ElMessage.warning('请填写所有颜色名称')
    return
  }
  if (sizes.some((size) => !size.name)) {
    ElMessage.warning('请填写所有尺码名称')
    return
  }
  if (new Set(colors.map((color) => color.name)).size !== colors.length) {
    ElMessage.warning('颜色名称不能重复')
    return
  }
  if (new Set(sizes.map((size) => size.name)).size !== sizes.length) {
    ElMessage.warning('尺码名称不能重复')
    return
  }
  if (createSkus.value.length !== colors.length * sizes.length) {
    ElMessage.warning('请先完善 SKU 矩阵')
    return
  }
  if (!validateSkuRows(createSkus.value)) {
    return
  }

  const payload = {
    categoryId: form.categoryId,
    name: form.name.trim(),
    subtitle: form.subtitle,
    mainImage: form.mainImage,
    detail: form.detail,
    status: form.status,
    sort: form.sort,
    colors,
    sizes,
    skus: createSkus.value.map((sku) => ({
      colorName: colors[sku.colorIndex].name,
      sizeName: sizes[sku.sizeIndex].name,
      skuCode: sku.skuCode.trim(),
      price: Number(sku.price),
      stock: Number(sku.stock),
      status: sku.status,
    })),
  }

  saving.value = true
  try {
    await createProduct(payload)
    ElMessage.success('商品已创建')
    router.push('/admin/products')
  } catch {
    // The request interceptor displays the error message.
  } finally {
    saving.value = false
  }
}

async function saveEdit() {
  if (!editSkus.value.length) {
    ElMessage.warning('请至少保留一个 SKU')
    return
  }
  if (!validateSkuRows(editSkus.value)) {
    return
  }

  saving.value = true
  try {
    await updateProduct(productId.value, {
      categoryId: form.categoryId,
      name: form.name.trim(),
      subtitle: form.subtitle,
      mainImage: form.mainImage,
      detail: form.detail,
      status: form.status,
      sort: form.sort,
    })
    await batchSaveSkus(
      productId.value,
      editSkus.value.map((sku) => ({
        id: sku.id,
        colorId: sku.colorId,
        sizeId: sku.sizeId,
        skuCode: sku.skuCode.trim(),
        price: Number(sku.price),
        stock: Number(sku.stock),
        status: sku.status,
      })),
    )
    ElMessage.success('商品已保存')
    router.push('/admin/products')
  } catch {
    // The request interceptor displays the error message.
  } finally {
    saving.value = false
  }
}

async function save() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  if (isEdit.value) {
    await saveEdit()
  } else {
    await saveCreate()
  }
}

onMounted(async () => {
  await fetchCategories()
  if (isEdit.value) {
    await fetchProduct()
  } else {
    rebuildCreateSkus()
  }
})
</script>

<template>
  <div class="admin-page edit-page" v-loading="loading">
    <header class="admin-page-head">
      <div>
        <p class="kicker">商品目录</p>
        <h2>{{ modeTitle }}</h2>
        <p class="page-lede">
          {{ isEdit ? '调整商品信息、SKU 价格与库存。' : '填写商品信息，配置颜色、尺码和 SKU 矩阵。' }}
        </p>
      </div>
      <div class="head-actions">
        <el-button @click="router.push('/admin/products')">返回列表</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存商品</el-button>
      </div>
    </header>

    <el-form ref="formRef" :model="form" :rules="formRules" label-position="top" class="product-form">
      <div class="edit-tabs" role="tablist">
        <button
          type="button"
          class="edit-tab"
          :class="{ active: activeTab === 'basic' }"
          @click="activeTab = 'basic'"
        >
          基本信息
        </button>
        <button
          type="button"
          class="edit-tab"
          :class="{ active: activeTab === 'specs' }"
          @click="activeTab = 'specs'"
        >
          规格与库存
        </button>
      </div>

      <div v-show="activeTab === 'basic'" class="basic-grid">
        <section class="form-panel">
          <el-form-item label="商品分类" prop="categoryId">
            <el-cascader
              v-model="form.categoryId"
              :options="categoryOptions"
              :props="cascaderProps"
              placeholder="选择分类"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="商品名称" prop="name">
            <el-input v-model="form.name" maxlength="100" placeholder="例如：纯棉圆领T恤" />
          </el-form-item>
          <el-form-item label="副标题" prop="subtitle">
            <el-input
              v-model="form.subtitle"
              maxlength="200"
              placeholder="例如：100% 精梳棉，柔软透气"
            />
          </el-form-item>
          <el-form-item label="商品详情" prop="detail">
            <el-input
              v-model="form.detail"
              type="textarea"
              :rows="6"
              placeholder="支持 HTML，用于商城详情页展示"
            />
          </el-form-item>
          <div class="form-row">
            <el-form-item label="上架状态" prop="status">
              <el-switch
                v-model="form.status"
                :active-value="1"
                :inactive-value="0"
                active-text="上架"
                inactive-text="下架"
              />
            </el-form-item>
            <el-form-item label="排序" prop="sort">
              <el-input-number v-model="form.sort" :min="0" :max="9999" />
            </el-form-item>
          </div>
        </section>

        <aside class="image-panel">
          <p class="panel-title">商品主图</p>
          <ImageUpload v-model="form.mainImage" />
          <p class="hint">建议 4:5 竖图，不超过 5MB；上传后可替换。</p>
        </aside>
      </div>

      <div v-show="activeTab === 'specs'" class="specs-panel">
        <section class="form-panel">
          <template v-if="!isEdit">
            <div class="spec-section">
              <div class="spec-head">
                <p class="panel-title">颜色</p>
                <el-button size="small" @click="addCreateColor">添加颜色</el-button>
              </div>
              <div class="spec-list">
                <div v-for="(color, index) in createColors" :key="index" class="spec-row">
                  <el-input v-model="color.name" maxlength="30" placeholder="颜色名称" />
                  <el-button link type="danger" @click="removeCreateColor(index)">删除</el-button>
                </div>
              </div>
            </div>

            <div class="spec-section">
              <div class="spec-head">
                <p class="panel-title">尺码</p>
                <el-button size="small" @click="addCreateSize">添加尺码</el-button>
              </div>
              <div class="spec-list">
                <div v-for="(size, index) in createSizes" :key="index" class="spec-row">
                  <el-input v-model="size.name" maxlength="30" placeholder="尺码名称" />
                  <el-button link type="danger" @click="removeCreateSize(index)">删除</el-button>
                </div>
              </div>
            </div>
          </template>

          <template v-else>
            <div class="spec-section">
              <p class="panel-title">颜色</p>
              <div class="readonly-specs">
                <el-tag v-for="color in editColors" :key="color.id" effect="plain">
                  {{ color.name }}
                </el-tag>
              </div>
            </div>
            <div class="spec-section">
              <p class="panel-title">尺码</p>
              <div class="readonly-specs">
                <el-tag v-for="size in editSizes" :key="size.id" effect="plain">
                  {{ size.name }}
                </el-tag>
              </div>
            </div>
            <p class="hint">颜色和尺码创建后暂不支持修改；可调整下方 SKU 的价格与库存。</p>
          </template>
        </section>

        <section class="form-panel matrix-panel">
          <div class="spec-head">
            <p class="panel-title">SKU 矩阵</p>
            <span class="hint">
              {{ isEdit ? '编辑现有 SKU' : '填写每个颜色 × 尺码组合' }}
            </span>
          </div>

          <div class="table-scroll">
            <table class="sku-table">
              <thead>
                <tr>
                  <th>颜色</th>
                  <th>尺码</th>
                  <th>SKU 编码</th>
                  <th>价格（元）</th>
                  <th>库存</th>
                  <th>状态</th>
                </tr>
              </thead>
              <tbody v-if="!isEdit">
                <tr v-for="sku in createSkus" :key="`${sku.colorIndex}-${sku.sizeIndex}`">
                  <td>{{ createColors[sku.colorIndex]?.name || '—' }}</td>
                  <td>{{ createSizes[sku.sizeIndex]?.name || '—' }}</td>
                  <td><el-input v-model="sku.skuCode" maxlength="64" /></td>
                  <td>
                    <el-input-number
                      v-model="sku.price"
                      :min="0.01"
                      :precision="2"
                      :step="1"
                      controls-position="right"
                    />
                  </td>
                  <td>
                    <el-input-number
                      v-model="sku.stock"
                      :min="0"
                      :step="1"
                      controls-position="right"
                    />
                  </td>
                  <td><el-switch v-model="sku.status" :active-value="1" :inactive-value="0" /></td>
                </tr>
              </tbody>
              <tbody v-else>
                <tr v-for="sku in editSkus" :key="sku.id">
                  <td>{{ sku.colorName }}</td>
                  <td>{{ sku.sizeName }}</td>
                  <td><el-input v-model="sku.skuCode" maxlength="64" /></td>
                  <td>
                    <el-input-number
                      v-model="sku.price"
                      :min="0.01"
                      :precision="2"
                      :step="1"
                      controls-position="right"
                    />
                  </td>
                  <td>
                    <el-input-number
                      v-model="sku.stock"
                      :min="0"
                      :step="1"
                      controls-position="right"
                    />
                  </td>
                  <td><el-switch v-model="sku.status" :active-value="1" :inactive-value="0" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </el-form>

    <div class="edit-actions">
      <el-button @click="router.push('/admin/products')">取消</el-button>
      <el-button type="primary" :loading="saving" @click="save">保存商品</el-button>
    </div>
  </div>
</template>

<style scoped>
.edit-page {
  max-width: 1180px;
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

.head-actions {
  display: flex;
  gap: 10px;
}

.edit-tabs {
  display: flex;
  gap: 28px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--line);
}

.edit-tab {
  position: relative;
  padding: 14px 0;
  border: 0;
  background: transparent;
  color: var(--ink-soft);
  font-size: 13px;
  cursor: pointer;
}

.edit-tab.active {
  color: var(--ink);
}

.edit-tab.active::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: var(--forest);
}

.basic-grid {
  display: grid;
  grid-template-columns: 1.45fr 0.55fr;
  gap: 20px;
  align-items: start;
}

.form-panel,
.image-panel {
  padding: 24px;
  border: 1px solid var(--line);
  background: var(--white);
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.panel-title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
}

.image-panel .panel-title {
  margin-bottom: 16px;
}

.hint {
  margin: 10px 0 0;
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.7;
}

.specs-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.spec-section {
  margin-bottom: 22px;
}

.spec-section:last-of-type {
  margin-bottom: 0;
}

.spec-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.spec-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.spec-row {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 230px;
}

.readonly-specs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.matrix-panel {
  padding-bottom: 20px;
}

.table-scroll {
  overflow-x: auto;
}

.sku-table {
  width: 100%;
  min-width: 780px;
  border-collapse: collapse;
  font-size: 12px;
}

.sku-table th {
  padding: 10px 12px;
  border-bottom: 1px solid var(--line);
  background: var(--paper);
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
  text-align: left;
  white-space: nowrap;
}

.sku-table td {
  padding: 10px 12px;
  border-bottom: 1px solid rgba(216, 210, 196, 0.6);
  vertical-align: middle;
}

.sku-table tbody tr:last-child td {
  border-bottom: 0;
}

.sku-table :deep(.el-input-number) {
  width: 132px;
}

.edit-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid var(--line);
}

@media (max-width: 900px) {
  .admin-page-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .basic-grid {
    grid-template-columns: 1fr;
  }

  .form-row {
    grid-template-columns: 1fr;
  }

  .head-actions {
    width: 100%;
    justify-content: flex-end;
  }
}

@media (max-width: 560px) {
  .spec-row {
    width: 100%;
  }

  .edit-actions {
    flex-direction: column-reverse;
  }
}
</style>
