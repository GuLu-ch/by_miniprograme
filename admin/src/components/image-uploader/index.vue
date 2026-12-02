<script setup lang="ts">
import { ref } from 'vue';
import { NButton, NSpin } from 'naive-ui';
import AppIcon from '@/components/app-icon/index.vue';
import { uploadImage } from '@/service/api/upload';

interface Props {
  /** 图片地址 */
  value?: string;
  /** 是否禁用 */
  disabled?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  value: '',
  disabled: false
});

const emit = defineEmits<{
  'update:value': [value: string];
}>();

const fileInput = ref<HTMLInputElement | null>(null);
const uploading = ref(false);

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_SIZE = 5 * 1024 * 1024;

function pickFile(): void {
  if (props.disabled || uploading.value) return;
  fileInput.value?.click();
}

function removeImage(): void {
  emit('update:value', '');
}

async function handleFileChange(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = '';
  if (!file) return;

  if (!ALLOWED_TYPES.includes(file.type)) {
    window.$message?.warning('仅支持 JPG / PNG / WebP 图片');
    return;
  }
  if (file.size > MAX_SIZE) {
    window.$message?.warning('图片不能超过 5MB');
    return;
  }

  uploading.value = true;
  try {
    const result = await uploadImage(file);
    emit('update:value', result.url);
    window.$message?.success('图片上传成功');
  } catch {
    // 请求层已统一提示
  } finally {
    uploading.value = false;
  }
}
</script>

<template>
  <div class="image-uploader">
    <button
      type="button"
      class="image-uploader__preview"
      :disabled="disabled || uploading"
      @click="pickFile"
    >
      <img v-if="value" :src="value" alt="菜品图片" />
      <span v-else class="image-uploader__placeholder">
        <AppIcon name="image" :size="26" />
        <span>点击上传图片</span>
      </span>
      <span v-if="uploading" class="image-uploader__loading">
        <NSpin size="small" />
      </span>
    </button>

    <div class="image-uploader__actions">
      <NButton size="small" secondary :loading="uploading" :disabled="disabled" @click="pickFile">
        {{ value ? '更换图片' : '选择图片' }}
      </NButton>
      <NButton v-if="value" size="small" quaternary :disabled="disabled || uploading" @click="removeImage">
        移除
      </NButton>
      <span class="image-uploader__tip">支持 JPG / PNG / WebP，不超过 5MB</span>
    </div>

    <input
      ref="fileInput"
      class="image-uploader__input"
      type="file"
      accept="image/jpeg,image/png,image/webp"
      @change="handleFileChange"
    />
  </div>
</template>

<style scoped>
.image-uploader {
  width: 100%;
  max-width: 380px;
}

.image-uploader__preview {
  position: relative;
  display: flex;
  width: 100%;
  aspect-ratio: 16 / 9;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  padding: 0;
  border: 1px dashed #d8dce5;
  border-radius: 6px;
  background: #fafafc;
  color: var(--soy-text-muted);
  cursor: pointer;
  transition:
    border-color 0.2s,
    background-color 0.2s;
}

.image-uploader__preview:hover:not(:disabled) {
  border-color: var(--soy-primary);
  background: var(--soy-primary-color1);
}

.image-uploader__preview:disabled {
  cursor: not-allowed;
  opacity: 0.7;
}

.image-uploader__preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.image-uploader__placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.image-uploader__loading {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgb(255 255 255 / 65%);
}

.image-uploader__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}

.image-uploader__tip {
  color: var(--soy-text-muted);
  font-size: 11.5px;
}

.image-uploader__input {
  display: none;
}
</style>
