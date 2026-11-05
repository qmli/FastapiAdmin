<!-- 单文件上传：点击或拖拽，上传到 /common/file/upload。v-model 绑定文件地址，供表单和其他页面复用。 -->
<template>
  <div
    class="fa-file-upload"
    :class="{ 'is-over': dragOver, 'is-disabled': disabled }"
    @dragenter.prevent="onDragEnter"
    @dragover.prevent="onDragOver"
    @dragleave.prevent="onDragLeave"
    @drop.prevent="onDrop"
  >
    <div v-if="hasFile" class="file-item" title="拖拽文件可替换">
      <el-icon class="file-item-icon"><Document /></el-icon>
      <el-link
        v-if="modelValue"
        type="primary"
        :href="modelValue"
        target="_blank"
        :underline="false"
        class="file-item-name"
      >
        {{ displayName }}
      </el-link>
      <span v-else class="file-item-name">{{ displayName }}</span>
      <el-icon
        v-if="!disabled"
        class="file-item-action"
        title="移除"
        @click.stop="handleRemove"
      >
        <CircleCloseFilled />
      </el-icon>
    </div>

    <button
      v-else
      type="button"
      class="dropzone"
      :disabled="disabled || uploading"
      @click="openPicker"
    >
      <el-icon class="dropzone-icon" :class="{ 'is-loading': uploading }">
        <Loading v-if="uploading" />
        <UploadFilled v-else />
      </el-icon>
      <span class="dropzone-title">{{ statusText }}</span>
      <span v-if="uploading" class="progress-track">
        <span class="progress-bar" :style="{ width: `${progress}%` }"></span>
      </span>
    </button>

    <div v-if="tip" class="file-tip">{{ tip }}</div>

    <input
      ref="fileInputRef"
      class="file-input"
      type="file"
      :accept="accept"
      :disabled="disabled || uploading"
      @change="onFileChange"
    />
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";
import { CircleCloseFilled, Document, Loading, UploadFilled } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { request } from "@utils";
import type { AxiosResponse } from "axios";

defineOptions({ name: "FaFileUpload" });

type UploadType = "file" | "avatar" | "param" | "resource";

interface Props {
  /** 允许的文件类型（accept 语法，默认不限） */
  accept?: string;
  /** 文件大小上限（MB）。超过 8MB 自动分片，总上限与后端分片上限一致 */
  maxSize?: number;
  /** 拖拽区下方的补充说明 */
  tip?: string;
  /** 拖拽区主文案 */
  dragText?: string;
  /** 已有文件的展示名。编辑回填时传入，避免只显示路径 */
  fileName?: string;
  /** 通用上传接口的 upload_type */
  uploadType?: UploadType;
  /** 禁用选择、拖拽和移除 */
  disabled?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  accept: "",
  maxSize: 500,
  tip: "",
  dragText: "点击或拖拽文件到此处上传",
  fileName: "",
  uploadType: "file",
  disabled: false,
});

const modelValue = defineModel<string | null>({ default: "" });
const uploading = defineModel<boolean>("uploading", { default: false });

const emit = defineEmits<{
  success: [file: UploadFilePath];
  remove: [];
}>();

const CHUNK_BYTES = 8 * 1024 * 1024;

interface ChunkInitResult {
  upload_id: string;
  chunk_size: number;
  total_chunks: number;
}

const fileInputRef = ref<HTMLInputElement>();
const dragOver = ref(false);
const progress = ref(0);
let requestId = 0;
let alive = true;

const statusText = computed(() => {
  if (!uploading.value) return props.dragText;
  if (progress.value > 0) return `正在上传 ${progress.value}%`;
  return "正在上传...";
});

const hasFile = computed(() => Boolean(modelValue.value));

const displayName = computed(() => {
  if (props.fileName) return props.fileName;
  const url = modelValue.value;
  if (!url) return "";
  const clean = url.split("?")[0] ?? url;
  try {
    const { pathname } = new URL(clean, window.location.origin);
    return pathname.split("/").filter(Boolean).pop() || url;
  } catch {
    return clean.split("/").filter(Boolean).pop() || url;
  }
});

function abort() {
  requestId += 1;
  uploading.value = false;
  progress.value = 0;
  dragOver.value = false;
}

defineExpose({ abort });

onBeforeUnmount(() => {
  alive = false;
  abort();
});

function openPicker() {
  if (props.disabled || uploading.value) return;
  fileInputRef.value?.click();
}

function handleRemove() {
  if (props.disabled || uploading.value) return;
  abort();
  modelValue.value = "";
  emit("remove");
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  void acceptAndUpload(file);
}

function onDragEnter() {
  if (props.disabled || uploading.value) return;
  dragOver.value = true;
}

function onDragOver() {
  if (props.disabled || uploading.value) return;
  dragOver.value = true;
}

function onDragLeave(event: DragEvent) {
  const current = event.currentTarget as HTMLElement | null;
  const related = event.relatedTarget as Node | null;
  if (current && related && current.contains(related)) return;
  dragOver.value = false;
}

function onDrop(event: DragEvent) {
  dragOver.value = false;
  if (props.disabled || uploading.value) return;
  const files = event.dataTransfer?.files;
  if (!files?.length) return;
  if (files.length > 1) {
    ElMessage.warning("一次只能上传一个文件");
  }
  const file = files[0];
  if (!file) return;
  void acceptAndUpload(file);
}

function fileAccepted(file: File) {
  const accept = props.accept.trim();
  if (!accept) return true;
  const name = file.name.toLowerCase();
  const type = file.type.toLowerCase();
  return accept
    .split(",")
    .map((item) => item.trim().toLowerCase())
    .filter(Boolean)
    .some((token) => {
      if (token.startsWith(".")) return name.endsWith(token);
      if (token.endsWith("/*")) return type.startsWith(token.slice(0, -1));
      return type === token;
    });
}

async function acceptAndUpload(file: File) {
  if (!fileAccepted(file)) {
    ElMessage.warning("文件类型不支持");
    return;
  }
  if (file.size > props.maxSize * 1024 * 1024) {
    ElMessage.warning(`文件大小不能超过 ${props.maxSize}MB`);
    return;
  }
  await doUpload(file);
}

function applyUploaded(info: UploadFilePath | undefined) {
  if (!info?.file_url || !info.file_path) {
    ElMessage.error("上传失败，未返回文件地址");
    return;
  }
  modelValue.value = info.file_url;
  emit("success", info);
  ElMessage.success("上传成功");
}

async function doUpload(file: File) {
  const currentId = ++requestId;
  uploading.value = true;
  progress.value = 0;
  try {
    if (file.size > CHUNK_BYTES) {
      await doChunkUpload(file, currentId);
      return;
    }
    const formData = new FormData();
    formData.append("file", file);
    const response = await request.post<
      ApiResponse<UploadFilePath>,
      AxiosResponse<ApiResponse<UploadFilePath>>
    >("/common/file/upload", formData, {
      params: { upload_type: props.uploadType },
      headers: { "Content-Type": "multipart/form-data" },
      showSuccessMessage: false,
    });
    if (!alive || currentId !== requestId) return;
    applyUploaded(response.data.data);
  } catch {
    // 接口错误已由拦截器提示
  } finally {
    if (alive && currentId === requestId) {
      uploading.value = false;
      progress.value = 0;
    }
  }
}

async function doChunkUpload(file: File, currentId: number) {
  const initResponse = await request.post<
    ApiResponse<ChunkInitResult>,
    AxiosResponse<ApiResponse<ChunkInitResult>>
  >(
    "/common/file/upload/chunk/init",
    {
      filename: file.name,
      file_size: file.size,
      upload_type: props.uploadType,
    },
    { showSuccessMessage: false }
  );
  if (!alive || currentId !== requestId) return;
  const task = initResponse.data.data;
  if (!task?.upload_id || !task.chunk_size || !task.total_chunks) {
    ElMessage.error("创建上传任务失败");
    return;
  }

  for (let index = 0; index < task.total_chunks; index += 1) {
    if (!alive || currentId !== requestId) return;
    const start = index * task.chunk_size;
    const end = Math.min(file.size, start + task.chunk_size);
    await uploadChunk(task.upload_id, index, file.slice(start, end), file.name);
    progress.value = Math.round(((index + 1) / task.total_chunks) * 100);
  }
  if (!alive || currentId !== requestId) return;

  const done = await request.post<
    ApiResponse<UploadFilePath>,
    AxiosResponse<ApiResponse<UploadFilePath>>
  >(
    "/common/file/upload/chunk/complete",
    { upload_id: task.upload_id },
    { showSuccessMessage: false }
  );
  if (!alive || currentId !== requestId) return;
  applyUploaded(done.data.data);
}

async function uploadChunk(uploadId: string, index: number, blob: Blob, filename: string) {
  let lastError: unknown;
  for (let attempt = 0; attempt < 2; attempt += 1) {
    const formData = new FormData();
    formData.append("upload_id", uploadId);
    formData.append("index", String(index));
    formData.append("file", blob, filename);
    try {
      await request.post("/common/file/upload/chunk", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        showSuccessMessage: false,
        showErrorMessage: attempt === 1,
      });
      return;
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError;
}
</script>

<style scoped>
.fa-file-upload {
  width: 100%;
}

.dropzone,
.file-item {
  box-sizing: border-box;
}

.fa-file-upload.is-disabled {
  cursor: not-allowed;
  opacity: 0.6;
}

.file-input {
  display: none;
}

.dropzone {
  display: flex;
  flex-direction: column;
  gap: 4px;
  align-items: center;
  justify-content: center;
  width: 100%;
  min-height: 108px;
  padding: 16px;
  font: inherit;
  color: var(--el-text-color-regular);
  cursor: pointer;
  background: var(--el-fill-color-blank);
  border: 1px dashed var(--el-border-color);
  border-radius: var(--el-border-radius-base);
}

.dropzone:hover:not(:disabled),
.fa-file-upload.is-over .dropzone,
.fa-file-upload.is-over .file-item {
  background: var(--el-color-primary-light-9);
  border-color: var(--el-color-primary);
}

.dropzone:disabled {
  cursor: not-allowed;
}

.dropzone-icon {
  font-size: 28px;
  color: var(--el-color-primary);
}

.dropzone-icon.is-loading {
  animation: fa-file-upload-spin 1s linear infinite;
}

.dropzone-title {
  font-size: 14px;
  line-height: 1.4;
}

.progress-track {
  width: min(100%, 240px);
  height: 4px;
  overflow: hidden;
  background: var(--el-border-color-lighter);
  border-radius: 999px;
}

.progress-bar {
  display: block;
  height: 100%;
  background: var(--el-color-primary);
}

.dropzone:focus-visible {
  outline: 2px solid var(--el-color-primary);
  outline-offset: 2px;
}

.file-tip {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.4;
  color: var(--el-text-color-secondary);
}

.file-item {
  display: flex;
  gap: 6px;
  align-items: center;
  min-width: 0;
  min-height: 40px;
  padding: 8px 12px;
  background: var(--el-fill-color-blank);
  border: 1px dashed var(--el-border-color);
  border-radius: var(--el-border-radius-base);
}

.file-item-icon {
  flex-shrink: 0;
  color: var(--el-color-primary);
}

.file-item-name {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-item-action {
  flex-shrink: 0;
  margin-left: auto;
  color: var(--el-text-color-secondary);
  cursor: pointer;
}

.file-item-action:hover {
  color: var(--el-color-danger);
}

@keyframes fa-file-upload-spin {
  from {
    transform: rotate(0deg);
  }

  to {
    transform: rotate(360deg);
  }
}
</style>
