<script setup lang="ts">
import { ref, watch } from 'vue';
import { NButton, NForm, NFormItem, NInput, NModal } from 'naive-ui';

interface Props {
  show: boolean;
  title?: string;
  loading?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  title: '驳回申请',
  loading: false
});

const emit = defineEmits<{
  'update:show': [value: boolean];
  confirm: [reason: string];
}>();

const reason = ref('');

watch(
  () => props.show,
  (visible) => {
    if (visible) reason.value = '';
  }
);

function close(): void {
  emit('update:show', false);
}

function submit(): void {
  const value = reason.value.trim();
  if (!value) {
    window.$message?.warning('请填写驳回原因');
    return;
  }
  emit('confirm', value);
}
</script>

<template>
  <NModal
    :show="show"
    preset="card"
    :title="title"
    :style="{ width: '460px', maxWidth: 'calc(100vw - 28px)' }"
    :mask-closable="!loading"
    @update:show="emit('update:show', $event)"
  >
    <NForm label-placement="top" :show-require-mark="false">
      <NFormItem label="驳回原因" required>
        <NInput
          v-model:value="reason"
          type="textarea"
          maxlength="200"
          show-count
          :autosize="{ minRows: 3, maxRows: 6 }"
          placeholder="请说明具体原因，员工端会展示这段内容"
        />
      </NFormItem>
    </NForm>

    <template #footer>
      <div class="reject-modal__footer">
        <NButton :disabled="loading" @click="close">取消</NButton>
        <NButton type="error" :loading="loading" @click="submit">确认驳回</NButton>
      </div>
    </template>
  </NModal>
</template>

<style scoped>
.reject-modal__footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
