<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createCategory,
  deleteCategory,
  getAdminCategoryTree,
  updateCategory,
} from '@/api/category'

const loading = ref(false)
const tree = ref([])
const dialogVisible = ref(false)
const saving = ref(false)
const formRef = ref()
const editingId = ref(null)

const form = reactive({
  name: '',
  parentId: 0,
  sort: 0,
  status: 1,
})

const rules = {
  name: [
    { required: true, message: '请输入分类名称', trigger: 'blur' },
    { max: 50, message: '分类名称不能超过 50 个字符', trigger: 'blur' },
  ],
}

const parentOptions = computed(() => [
  { id: 0, name: '一级分类' },
  ...tree.value
    .filter((category) => category.id !== editingId.value)
    .map((category) => ({ id: category.id, name: category.name })),
])

const dialogTitle = computed(() => (editingId.value ? '编辑分类' : '新建分类'))

async function fetchTree() {
  loading.value = true
  try {
    tree.value = await getAdminCategoryTree()
  } finally {
    loading.value = false
  }
}

function openCreate(parentId = 0) {
  editingId.value = null
  Object.assign(form, { name: '', parentId, sort: 0, status: 1 })
  dialogVisible.value = true
}

function openEdit(row) {
  editingId.value = row.id
  Object.assign(form, {
    name: row.name,
    parentId: row.parentId,
    sort: row.sort,
    status: row.status,
  })
  dialogVisible.value = true
}

async function submit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  saving.value = true
  try {
    const payload = {
      name: form.name.trim(),
      parentId: form.parentId ?? 0,
      sort: form.sort ?? 0,
      status: form.status,
    }
    if (editingId.value) {
      await updateCategory(editingId.value, payload)
    } else {
      await createCategory(payload)
    }
    ElMessage.success('保存成功')
    dialogVisible.value = false
    fetchTree()
  } catch {
    // The request interceptor displays the error message.
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确定删除分类「${row.name}」吗？`, '删除分类', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
    await deleteCategory(row.id)
    ElMessage.success('分类已删除')
    fetchTree()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(fetchTree)
</script>

<template>
  <div class="admin-page">
    <header class="admin-page-head">
      <div>
        <p class="kicker">分类结构</p>
        <h2>分类与导航</h2>
        <p class="page-lede">维护男装、女装、童装等一级分类及其下属二级分类。</p>
      </div>
      <el-button type="primary" @click="openCreate(0)">新建一级分类</el-button>
    </header>

    <section class="admin-panel">
      <el-table
        v-loading="loading"
        :data="tree"
        row-key="id"
        :tree-props="{ children: 'children' }"
        default-expand-all
        empty-text="暂无分类"
        class="category-table"
      >
        <el-table-column prop="name" label="分类名称" min-width="240" />
        <el-table-column prop="sort" label="排序" width="100" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'info'" effect="plain" size="small">
              {{ row.status === 1 ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
            <el-button
              v-if="row.parentId === 0"
              link
              size="small"
              @click="openCreate(row.id)"
            >
              添加子分类
            </el-button>
            <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="420px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <el-form-item label="父分类" prop="parentId">
          <el-select v-model="form.parentId" style="width: 100%">
            <el-option
              v-for="option in parentOptions"
              :key="option.id"
              :label="option.name"
              :value="option.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="form.name" maxlength="50" placeholder="例如：男装 / T恤" />
        </el-form-item>
        <el-form-item label="排序" prop="sort">
          <el-input-number v-model="form.sort" :min="0" :max="9999" />
        </el-form-item>
        <el-form-item label="状态" prop="status">
          <el-switch
            v-model="form.status"
            :active-value="1"
            :inactive-value="0"
            active-text="启用"
            inactive-text="停用"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.admin-page {
  max-width: 1100px;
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

.admin-panel {
  border: 1px solid var(--line);
  background: var(--white);
}

.category-table {
  --el-table-border-color: var(--line);
  --el-table-header-bg-color: var(--paper);
  --el-table-row-hover-bg-color: rgba(62, 90, 70, 0.04);
}

.category-table :deep(th.el-table__cell) {
  height: 44px;
  background: var(--paper);
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
}

.category-table :deep(td.el-table__cell) {
  padding: 12px 0;
}

@media (max-width: 760px) {
  .admin-page-head {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
