<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import { getAdminUsers, resetUserPassword, updateUserStatus } from '@/api/adminUser'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const currentUserId = computed(() => userStore.userInfo?.id)

const loading = ref(false)
const users = ref([])
const total = ref(0)
const pageNum = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const role = ref(null)
const status = ref(null)

const roleOptions = [
  { value: 'USER', label: '会员' },
  { value: 'ADMIN', label: '管理员' },
]

async function fetchUsers() {
  loading.value = true
  try {
    const params = { pageNum: pageNum.value, pageSize: pageSize.value }
    if (keyword.value.trim()) {
      params.keyword = keyword.value.trim()
    }
    if (role.value) {
      params.role = role.value
    }
    if (status.value !== null) {
      params.status = status.value
    }
    const data = await getAdminUsers(params)
    users.value = data.list || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function search() {
  pageNum.value = 1
  fetchUsers()
}

function reset() {
  keyword.value = ''
  role.value = null
  status.value = null
  pageNum.value = 1
  fetchUsers()
}

function handlePageChange(page) {
  pageNum.value = page
  fetchUsers()
}

async function toggleStatus(user) {
  const next = user.status === 1 ? 0 : 1
  if (next === 0) {
    try {
      await ElMessageBox.confirm(
        `禁用后「${user.username}」将无法登录，确定继续吗？`,
        '禁用账号',
        {
          type: 'warning',
          confirmButtonText: '禁用',
          cancelButtonText: '取消',
        },
      )
    } catch {
      return
    }
  }
  try {
    await updateUserStatus(user.id, next)
    ElMessage.success(next === 1 ? '账号已启用' : '账号已禁用')
    fetchUsers()
  } catch {
    // The request interceptor displays the error message.
  }
}

async function resetPassword(user) {
  try {
    await ElMessageBox.confirm(
      `确定把「${user.username}」的密码重置为 123456 吗？`,
      '重置密码',
      {
        type: 'warning',
        confirmButtonText: '重置',
        cancelButtonText: '取消',
      },
    )
    await resetUserPassword(user.id)
    ElMessage.success('密码已重置为 123456')
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(fetchUsers)
</script>

<template>
  <div class="admin-page">
    <header class="admin-page-head">
      <div>
        <p class="kicker">会员账号</p>
        <h2>用户与权限</h2>
        <p class="page-lede">查看商城会员、启用或禁用账号、重置密码。</p>
      </div>
    </header>

    <div class="admin-toolbar">
      <el-input
        v-model="keyword"
        class="toolbar-search"
        placeholder="用户名 / 昵称 / 手机号"
        :prefix-icon="Search"
        clearable
        @keyup.enter="search"
      />
      <el-select v-model="role" class="toolbar-select-sm" placeholder="全部角色" clearable>
        <el-option
          v-for="option in roleOptions"
          :key="option.value"
          :label="option.label"
          :value="option.value"
        />
      </el-select>
      <el-select v-model="status" class="toolbar-select-sm" placeholder="全部状态" clearable>
        <el-option label="正常" :value="1" />
        <el-option label="禁用" :value="0" />
      </el-select>
      <el-button @click="search">搜索</el-button>
      <el-button text @click="reset">重置</el-button>
    </div>

    <section class="admin-panel">
      <el-table
        v-loading="loading"
        :data="users"
        row-key="id"
        empty-text="暂无用户"
        class="user-table"
      >
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column label="用户名" min-width="150">
          <template #default="{ row }">
            <div class="user-cell">
              <span class="user-avatar">{{ (row.nickname || row.username || '?').slice(0, 1) }}</span>
              <div>
                <strong>{{ row.username }}</strong>
                <span>{{ row.nickname || '未设置昵称' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="手机号" width="140">
          <template #default="{ row }">{{ row.phone || '—' }}</template>
        </el-table-column>
        <el-table-column label="角色" width="100">
          <template #default="{ row }">
            <el-tag :type="row.role === 'ADMIN' ? 'warning' : 'info'" effect="plain" size="small">
              {{ row.role === 'ADMIN' ? '管理员' : '会员' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'" effect="plain" size="small">
              {{ row.status === 1 ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="createTime" label="注册时间" width="170" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <template v-if="row.id === currentUserId">
              <span class="current-user">当前登录账号</span>
            </template>
            <template v-else>
              <el-button link :type="row.status === 1 ? 'danger' : 'primary'" size="small" @click="toggleStatus(row)">
                {{ row.status === 1 ? '禁用' : '启用' }}
              </el-button>
              <el-button link size="small" @click="resetPassword(row)">重置密码</el-button>
            </template>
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
  max-width: 1180px;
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
  width: 240px;
}

.toolbar-select-sm {
  width: 130px;
}

.admin-panel {
  margin-top: 20px;
  border: 1px solid var(--line);
  background: var(--white);
}

.user-table {
  --el-table-border-color: var(--line);
  --el-table-header-bg-color: var(--paper);
  --el-table-row-hover-bg-color: rgba(62, 90, 70, 0.04);
}

.user-table :deep(th.el-table__cell) {
  height: 44px;
  background: var(--paper);
  color: var(--ink-soft);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.04em;
}

.user-table :deep(td.el-table__cell) {
  padding: 12px 0;
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-avatar {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--forest);
  color: var(--paper);
  font-family: var(--font-serif);
  font-size: 13px;
}

.user-cell div {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.user-cell strong {
  font-size: 12px;
  font-weight: 600;
}

.user-cell div span {
  color: var(--ink-soft);
  font-size: 10px;
}

.current-user {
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

@media (max-width: 760px) {
  .toolbar-search,
  .toolbar-select-sm {
    width: 100%;
  }
}
</style>
