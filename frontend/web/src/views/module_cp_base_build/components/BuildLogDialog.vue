<!-- 构建日志：深色终端，进行中时随记录追加滚动。 -->
<template>
  <FaDialog
    :model-value="modelValue"
    title="日志"
    width="960px"
    dialog-class="crud-embed-dialog"
    modal-class="crud-embed-dialog"
    form-mode="detail"
    confirm-text="关闭"
    @update:model-value="emit('update:modelValue', $event)"
    @close="emit('update:modelValue', false)"
  >
    <div v-if="record" class="log-panel">
      <header>
        <h3>日志</h3>
        <div class="log-actions">
          <ElButton size="small" @click="pending('打开输出目录')">打开输出目录</ElButton>
          <ElButton size="small" :disabled="!record.lines.length" @click="emit('clear')">
            清屏
          </ElButton>
        </div>
      </header>
      <ElProgress
        v-if="record.status === 'running'"
        class="log-progress"
        :percentage="record.progress"
        :stroke-width="8"
      />
      <div ref="logRef" class="log-body" role="log">
        <p v-if="!record.lines.length" class="log-empty">日志已清空</p>
        <p v-for="line in record.lines" :key="line.id" class="log-line" :class="line.kind">
          {{ line.text }}
        </p>
      </div>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import FaDialog from "@/components/modal/fa-dialog/index.vue";

export interface BuildLogLine {
  id: number;
  kind: "plain" | "warn" | "ok" | "pack";
  text: string;
}

export interface BuildLogRecord {
  status: string;
  progress: number;
  lines: BuildLogLine[];
}

const props = defineProps<{
  modelValue: boolean;
  record: BuildLogRecord | null;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  clear: [];
}>();

const logRef = ref<HTMLElement | null>(null);

watch(
  () => [props.modelValue, props.record?.lines.length] as const,
  async ([visible]) => {
    if (!visible) return;
    await nextTick();
    const log = logRef.value;
    if (log) log.scrollTop = log.scrollHeight;
  }
);

function pending(action: string) {
  ElMessage.info(`${action}将在接入构建服务后执行`);
}
</script>

<style lang="scss" scoped>
.log-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 420px;
}

.log-panel header,
.log-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.log-panel header {
  justify-content: space-between;
}

.log-panel h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}

.log-progress {
  flex-shrink: 0;
}

.log-body {
  flex: 1;
  height: 460px;
  padding: 12px;
  overflow: auto;
  font-family: Consolas, "Cascadia Mono", monospace;
  font-size: 12px;
  line-height: 20px;
  background: #0c100c;
  border-radius: 10px;
}

.log-line {
  margin: 0;
  color: #c5d0be;
  white-space: pre;
}

.log-line.pack {
  color: #d6f25c;
}

.log-line.ok {
  color: #8ee08a;
}

.log-empty {
  margin: 0;
  color: #6d7b68;
}
</style>
