<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { uploadImage } from '@/api/upload'

defineProps({
  modelValue: {
    type: String,
    default: '',
  },
})

const emit = defineEmits(['update:modelValue'])
const uploading = ref(false)

function beforeUpload(file) {
  if (!file.type?.startsWith('image/')) {
    ElMessage.warning('请选择图片文件')
    return false
  }
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.warning('图片不能超过 5MB')
    return false
  }
  return true
}

async function upload(options) {
  uploading.value = true
  try {
    const data = await uploadImage(options.file)
    emit('update:modelValue', data.url)
    ElMessage.success('图片上传成功')
  } finally {
    uploading.value = false
  }
}
</script>

<template>
  <el-upload
    class="image-upload"
    :show-file-list="false"
    :http-request="upload"
    :before-upload="beforeUpload"
    accept="image/*"
  >
    <div class="upload-box">
      <img v-if="modelValue" :src="modelValue" alt="商品主图" />
      <div v-else class="upload-placeholder">
        <el-icon :size="22"><Plus /></el-icon>
        <span>上传图片</span>
      </div>
      <div v-if="uploading" class="upload-mask">上传中…</div>
    </div>
  </el-upload>
</template>

<style scoped>
.image-upload {
  width: 100%;
}

.upload-box {
  position: relative;
  display: grid;
  place-items: center;
  width: 160px;
  height: 200px;
  overflow: hidden;
  border: 1px dashed var(--line);
  background: var(--paper);
  cursor: pointer;
  transition: border-color 200ms ease;
}

.upload-box:hover {
  border-color: var(--forest);
}

.upload-box img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.upload-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: var(--ink-soft);
  font-size: 11px;
}

.upload-mask {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  background: rgba(32, 36, 31, 0.52);
  color: var(--paper);
  font-size: 11px;
}
</style>
