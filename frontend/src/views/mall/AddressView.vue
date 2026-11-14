<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  createAddress,
  deleteAddress,
  getAddresses,
  setDefaultAddress,
  updateAddress,
} from '@/api/address'

const route = useRoute()
const router = useRouter()
const addresses = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const saving = ref(false)
const formRef = ref()
const editingId = ref(null)

const form = reactive({
  receiver: '',
  phone: '',
  province: '',
  city: '',
  district: '',
  detail: '',
  isDefault: 0,
})

const rules = {
  receiver: [{ required: true, message: '请输入收货人', trigger: 'blur' }],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '手机号格式不正确', trigger: 'blur' },
  ],
  detail: [{ required: true, message: '请输入详细地址', trigger: 'blur' }],
}

const dialogTitle = computed(() => (editingId.value ? '编辑收货地址' : '新增收货地址'))

async function fetchAddresses() {
  loading.value = true
  try {
    addresses.value = await getAddresses()
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingId.value = null
  Object.assign(form, {
    receiver: '',
    phone: '',
    province: '',
    city: '',
    district: '',
    detail: '',
    isDefault: 0,
  })
  dialogVisible.value = true
}

function openEdit(address) {
  editingId.value = address.id
  Object.assign(form, {
    receiver: address.receiver,
    phone: address.phone,
    province: address.province || '',
    city: address.city || '',
    district: address.district || '',
    detail: address.detail,
    isDefault: address.isDefault,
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
      receiver: form.receiver.trim(),
      phone: form.phone.trim(),
      province: form.province.trim() || null,
      city: form.city.trim() || null,
      district: form.district.trim() || null,
      detail: form.detail.trim(),
      isDefault: form.isDefault,
    }
    if (editingId.value) {
      await updateAddress(editingId.value, payload)
    } else {
      await createAddress(payload)
    }
    ElMessage.success('地址已保存')
    dialogVisible.value = false
    await fetchAddresses()
    if (route.query.redirect) {
      router.push(String(route.query.redirect))
    }
  } catch {
    // The request interceptor displays the error message.
  } finally {
    saving.value = false
  }
}

async function makeDefault(address) {
  try {
    await setDefaultAddress(address.id)
    ElMessage.success('已设为默认地址')
    fetchAddresses()
  } catch {
    // The request interceptor displays the error message.
  }
}

async function remove(address) {
  try {
    await ElMessageBox.confirm(`确定删除「${address.receiver}」的收货地址吗？`, '删除地址', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
    await deleteAddress(address.id)
    ElMessage.success('地址已删除')
    fetchAddresses()
  } catch {
    // Cancelled or the request interceptor already displayed the error.
  }
}

onMounted(fetchAddresses)
</script>

<template>
  <section class="container address-page">
    <header class="address-head">
      <div>
        <p class="kicker">收货地址</p>
        <h1>把包裹寄到哪里</h1>
        <p class="address-lede">最多保存多个地址，结算时可以选择其中一个。</p>
      </div>
      <el-button type="primary" @click="openCreate">新增地址</el-button>
    </header>

    <div v-if="addresses.length" class="address-grid" v-loading="loading">
      <article
        v-for="address in addresses"
        :key="address.id"
        class="address-card"
        :class="{ default: address.isDefault === 1 }"
      >
        <div class="address-card-head">
          <span class="address-receiver">{{ address.receiver }}</span>
          <span class="address-phone">{{ address.phone }}</span>
          <span v-if="address.isDefault === 1" class="default-tag">默认</span>
        </div>
        <p class="address-text">{{ address.fullAddress }}</p>
        <div class="address-actions">
          <el-button link type="primary" size="small" @click="openEdit(address)">编辑</el-button>
          <el-button
            v-if="address.isDefault !== 1"
            link
            size="small"
            @click="makeDefault(address)"
          >
            设为默认
          </el-button>
          <el-button link type="danger" size="small" @click="remove(address)">删除</el-button>
        </div>
      </article>
    </div>

    <div v-else class="address-empty" v-loading="loading">
      <p class="empty-mark">还没有收货地址</p>
      <p>添加一个地址，结算时就能直接选择。</p>
      <el-button type="primary" @click="openCreate">新增地址</el-button>
    </div>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-position="top">
        <div class="form-row">
          <el-form-item label="收货人" prop="receiver">
            <el-input v-model="form.receiver" maxlength="50" placeholder="请输入收货人" />
          </el-form-item>
          <el-form-item label="手机号" prop="phone">
            <el-input v-model="form.phone" maxlength="11" placeholder="请输入手机号" />
          </el-form-item>
        </div>
        <div class="form-row three">
          <el-form-item label="省份" prop="province">
            <el-input v-model="form.province" maxlength="50" placeholder="浙江省" />
          </el-form-item>
          <el-form-item label="城市" prop="city">
            <el-input v-model="form.city" maxlength="50" placeholder="杭州市" />
          </el-form-item>
          <el-form-item label="区县" prop="district">
            <el-input v-model="form.district" maxlength="50" placeholder="西湖区" />
          </el-form-item>
        </div>
        <el-form-item label="详细地址" prop="detail">
          <el-input
            v-model="form.detail"
            type="textarea"
            :rows="3"
            maxlength="200"
            placeholder="街道、门牌号、楼栋等"
          />
        </el-form-item>
        <el-form-item label="默认地址" prop="isDefault">
          <el-switch
            v-model="form.isDefault"
            :active-value="1"
            :inactive-value="0"
            active-text="设为默认"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存地址</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<style scoped>
.address-page {
  padding: 56px 0 20px;
}

.address-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
}

.address-head h1 {
  font-size: clamp(36px, 4.4vw, 56px);
}

.address-lede {
  margin: 12px 0 0;
  color: var(--ink-soft);
  font-size: 13px;
}

.address-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 18px;
  margin-top: 36px;
}

.address-card {
  padding: 22px;
  border: 1px solid var(--line);
  background: var(--white);
}

.address-card.default {
  border-color: var(--forest);
  box-shadow: inset 0 0 0 1px var(--forest);
}

.address-card-head {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.address-receiver {
  font-family: var(--font-serif);
  font-size: 20px;
}

.address-phone {
  color: var(--ink-soft);
  font-size: 12px;
}

.default-tag {
  margin-left: auto;
  padding: 2px 7px;
  border: 1px solid var(--forest);
  color: var(--forest);
  font-size: 10px;
}

.address-text {
  min-height: 44px;
  margin: 14px 0 18px;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.8;
}

.address-actions {
  display: flex;
  gap: 10px;
  padding-top: 12px;
  border-top: 1px solid var(--line);
}

.address-empty {
  margin-top: 36px;
  padding: 72px 0;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  text-align: center;
}

.empty-mark {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 28px;
}

.address-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.form-row.three {
  grid-template-columns: repeat(3, 1fr);
}

@media (max-width: 900px) {
  .address-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .address-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .form-row,
  .form-row.three {
    grid-template-columns: 1fr;
  }
}
</style>
