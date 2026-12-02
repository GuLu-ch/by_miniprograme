<script setup lang="ts">
import { ref } from 'vue';
import { NButton } from 'naive-ui';
import { uploadImage } from '@/service/api/upload';
import UserAvatar from '@/components/user-avatar/index.vue';

interface Props {
  /** 头像地址 */
  value?: string;
  /** 员工姓名，用于无头像时展示首字 */
  name: string;
  /** 头像尺寸 */
  size?: number;
  /** 是否禁用 */
  disabled?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  value: '',
  size: 72,
  disabled: false
});

const emit = defineEmits<{
  'update:value': [value: string];
}>();

const fileInput = ref<HTMLInputElement | null>(null);
const uploading = ref(false);

const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_SIZE = 5 * 1024 * 1024;

/** 打开系统文件选择器。 */
function pickFile(): void {
  if (props.disabled || uploading.value) return;
  fileInput.value?.click();
}

function clearAvatar(): void {
  emit('update:value', '');
}

/** 校验并上传头像，成功后写入表单。 */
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
    window.$message?.warning('头像不能超过 5MB');
    return;
  }

  uploading.value = true;
  try {
    const result = await uploadImage(file);
    emit('update:value', result.url);
    window.$message?.success('头像上传成功');
  } catch {
    // 请求层已统一展示错误提示
  } finally {
    uploading.value = false;
  }
}
</script>

<template>
  <div class="avatar-uploader">
    <UserAvatar :src="value" :name="name" :size="size" />

    <div class="avatar-uploader__body">
      <div class="avatar-uploader__actions">
        <NButton size="small" secondary :loading="uploading" :disabled="disabled" @click="pickFile">
          {{ value ? '更换头像' : '上传头像' }}
        </NButton>
        <NButton
          v-if="value"
          size="small"
          quaternary
          :disabled="disabled || uploading"
          @click="clearAvatar"
        >
          移除
        </NButton>
      </div>
      <p class="avatar-uploader__tip">支持 JPG / PNG / WebP，不超过 5MB</p>
    </div>

    <input
      ref="fileInput"
      class="avatar-uploader__input"
      type="file"
      accept="image/jpeg,image/png,image/webp"
      @change="handleFileChange"
    />
  </div>
</template>

<style scoped>
.avatar-uploader {
  display: flex;
  align-items: center;
  gap: 16px;
}

.avatar-uploader__body {
  min-width: 0;
}

.avatar-uploader__actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.avatar-uploader__tip {
  margin: 7px 0 0;
  color: var(--soy-text-muted);
  font-size: 12px;
  line-height: 1.5;
}

.avatar-uploader__input {
  display: none;
}
</style>
