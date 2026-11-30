<!-- 许可证页：列表维护记录。下载这条记录上已上传的许可证文件 -->
<template>
  <div class="fa-full-height">
    <FaSearchBar
      v-show="showSearchBar"
      ref="searchBarRef"
      v-model="searchForm"
      :items="businessSearchItems"
      :rules="searchBarRules"
      :is-expand="false"
      :show-expand="true"
      :show-reset="true"
      :show-search="true"
      :disabled-search="false"
      :default-expanded="false"
      include-audit
      @search="handleSearch"
      @reset="onResetSearch"
    />

    <ElCard class="fa-table-card" :style="{ 'margin-top': showSearchBar ? '12px' : '0' }">
      <FaTableHeader
        v-model:columns="columnChecks"
        v-model:showSearchBar="showSearchBar"
        :loading="loading"
        @refresh="refreshData"
      >
        <template #left>
          <FaTableHeaderLeft
            :remove-ids="selectedIds"
            :perm-create="['module_license:license:create']"
            :perm-delete="['module_license:license:delete']"
            :perm-patch="['module_license:license:patch']"
            :delete-loading="batchDeleting"
            :create-loading="createLoading"
            :more-loading="moreLoading"
            @add="handleAdd"
            @delete="handleBatchDelete"
            @more="handleMoreClick"
          />
        </template>
      </FaTableHeader>

      <FaTable
        ref="faTableRef"
        :loading="loading"
        :data="data"
        :columns="columns"
        :pagination="pagination"
        @selection-change="onTableSelectionChange"
        @pagination:size-change="handleSizeChange"
        @pagination:current-change="handleCurrentChange"
      />
    </ElCard>

    <FaDialog
      v-model="dialogVisible.visible"
      :title="dialogVisible.title"
      width="920px"
      dialog-class="crud-embed-dialog"
      modal-class="crud-embed-dialog"
      :form-mode="dialogVisible.type"
      :confirm-loading="submitLoading"
      @cancel="handleCloseDialog"
      @close="handleCloseDialog"
      @confirm="handleSubmit()"
    >
      <template v-if="dialogVisible.type === 'detail'">
        <FaDescriptions
          :column="4"
          :data="detailFormData"
          :items="detailItems"
          max-height="70vh"
        >
          <template #expire_time="{ row }">
            {{ formatExpire(row?.expire_time as string | undefined) }}
          </template>
          <template #file_name="{ row }">
            <ElLink
              v-if="hasLicenseFile(row) && hasAuth(`${PERM}:download`)"
              type="primary"
              :underline="false"
              @click="downloadLicense(row as LicenseTable)"
            >
              {{ licenseFileLabel(row) }}
            </ElLink>
            <span v-else>{{ hasLicenseFile(row) ? licenseFileLabel(row) : "未创建" }}</span>
          </template>
        </FaDescriptions>
      </template>
      <template v-else>
        <FaForm
          :key="formRenderKey"
          scrollbar
          max-height="70vh"
          ref="dataFormRef"
          v-model="formData"
          :items="dialogFormItems"
          :rules="rules"
          label-suffix=":"
          :label-width="110"
          label-position="right"
          :span="12"
          :gutter="16"
          :show-reset="false"
          :show-submit="false"
          class="crud-dialog-art-form"
        >
          <template #file_url>
            <FaFileUpload
              ref="licenseFileUploadRef"
              v-model="formData.file_url"
              v-model:uploading="fileUploading"
              :file-name="formData.origin_name || formData.file_name || ''"
              accept=".gif,.jpg,.jpeg,.png,.ico,.svg,.xls,.xlsx,.json,.zip,.7z,.rar,.tar,.gz,.tgz,.bz2,.xz"
              :max-size="500"
              drag-text="点击或拖拽文件到此处上传"
              tip="可选，支持压缩包、json、图片和表格，不超过 500MB。超过 8MB 自动分片上传"
              @success="applyLicenseFile"
              @remove="clearLicenseFile"
            />
          </template>
        </FaForm>
      </template>
    </FaDialog>

    <Teleport to="body">
      <div v-if="downloadProgress.visible" class="license-download-progress" role="status">
        <svg class="license-download-progress__icon" viewBox="0 0 16 16" aria-hidden="true">
          <circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" stroke-width="1.5" />
          <path d="M8 7.2V11" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          <circle cx="8" cy="5" r="0.8" fill="currentColor" />
        </svg>
        <div class="license-download-progress__body">
          <div class="license-download-progress__row">
            <span>正在下载许可证文件</span>
            <span class="license-download-progress__percent">
              {{ downloadProgress.percent == null ? "…" : `${downloadProgress.percent}%` }}
            </span>
          </div>
          <div class="license-download-progress__name" :title="downloadProgress.name">
            {{ downloadProgress.name }}
          </div>
          <ElProgress
            :percentage="downloadProgress.percent ?? 0"
            :indeterminate="downloadProgress.percent == null"
            :status="downloadProgress.percent === 100 ? 'success' : undefined"
            :stroke-width="6"
            :show-text="false"
          />
          <div class="license-download-progress__meta">{{ downloadProgressText }}</div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { saveAs } from "file-saver";
import { renderTableOperationCell, resolveStatusColumns, type TableOperationAction } from "@utils";
import { Auth } from "@/utils/auth";
import { useAuth } from "@/hooks/core/useAuth";
import type { AuditSearchFormParams } from "@/components/forms/fa-search-bar/auditSearchFormItems";
import type { FormItem } from "@/components/forms/fa-form/index.vue";
import LicenseAPI, {
  type LicenseForm,
  type LicenseTable,
} from "@/api/module_license/license";
import FaDescriptions from "@/components/display/fa-descriptions/index.vue";
import FaForm from "@/components/forms/fa-form/index.vue";
import FaTableHeader from "@/components/tables/fa-table-header/index.vue";

defineOptions({
  name: "LicenseDownload",
  inheritAttrs: false,
});

const PERM = "module_license:license";
const { hasAuth } = useAuth();

function textOf(value: unknown) {
  return typeof value === "string" ? value : "";
}

function hasLicenseFile(row?: Record<string, unknown> | LicenseTable | null) {
  if (!row) return false;
  return Boolean(textOf(row.file_path) || textOf(row.origin_name) || textOf(row.file_name));
}

function licenseFileLabel(row?: Record<string, unknown> | LicenseTable | null) {
  return textOf(row?.origin_name) || textOf(row?.file_name);
}

const STATUS_OPTIONS = [
  { label: "正常", value: 0 },
  { label: "停用", value: 1 },
] as const;

const TYPE_OPTIONS = [
  { label: "试用", value: "trial" },
  { label: "标准", value: "standard" },
  { label: "企业", value: "enterprise" },
] as const;

const TYPE_LABEL: Record<string, string> = {
  trial: "试用",
  standard: "标准",
  enterprise: "企业",
};

const createInitialFormData = (): LicenseForm => ({
  id: undefined,
  name: "",
  license_key: "",
  holder: "",
  license_type: "standard",
  expire_time: undefined,
  status: 0,
  description: undefined,
  file_path: null,
  file_name: null,
  origin_name: null,
  file_url: null,
});

type LicenseSearchForm = {
  name?: string;
  holder?: string;
  license_type?: string;
  status?: number;
} & AuditSearchFormParams;

const searchForm = ref<LicenseSearchForm>({
  name: undefined,
  holder: undefined,
  license_type: undefined,
  status: undefined,
  created_id: undefined,
  updated_id: undefined,
  created_time: [],
  updated_time: [],
});

const showSearchBar = ref(true);
const searchBarRef = ref<{ validate: () => Promise<boolean> } | null>(null);
const searchBarRules: Record<string, unknown> = {};

const businessSearchItems = computed(() => [
  {
    label: "名称",
    key: "name",
    type: "input",
    placeholder: "请输入名称",
    clearable: true,
    span: 6,
  },
  {
    label: "授权对象",
    key: "holder",
    type: "input",
    placeholder: "请输入授权对象",
    clearable: true,
    span: 6,
  },
  {
    label: "类型",
    key: "license_type",
    type: "select",
    props: {
      placeholder: "请选择类型",
      options: TYPE_OPTIONS,
      clearable: true,
    },
    span: 6,
  },
  {
    label: "状态",
    key: "status",
    type: "select",
    props: {
      placeholder: "请选择状态",
      options: STATUS_OPTIONS,
      clearable: true,
    },
    span: 6,
  },
]);

const faTableRef = ref<{ elTableRef?: { clearSelection: () => void } } | null>(null);
const { selectedIds, batchDeleting, onTableSelectionChange } =
  useTableSelection<LicenseTable>();

const createLoading = ref(false);
const moreLoading = ref(false);

function typeLabel(value?: string) {
  if (!value) return "—";
  return TYPE_LABEL[value] ?? value;
}

function formatExpire(value?: string) {
  if (!value) return "永久";
  const time = new Date(value.replace(/-/g, "/")).getTime();
  if (!Number.isNaN(time) && time < Date.now()) return `${value}（已过期）`;
  return value;
}

const {
  columns,
  columnChecks,
  data,
  loading,
  pagination,
  getData,
  replaceSearchParams,
  resetSearchParams,
  handleSizeChange,
  handleCurrentChange,
  refreshData,
  refreshCreate,
  refreshUpdate,
  refreshRemove,
} = useTable({
  core: {
    apiFn: LicenseAPI.listLicense,
    apiParams: {
      page_no: 1,
      page_size: 10,
    },
    columnsFactory: resolveStatusColumns<LicenseTable>(() => [
      { type: "selection", width: 48, fixed: "left" },
      { type: "globalIndex", width: 56, label: "序号" },
      { prop: "name", label: "名称", minWidth: 140, showOverflowTooltip: true },
      { prop: "license_key", label: "许可证密钥", minWidth: 220, showOverflowTooltip: true },
      { prop: "holder", label: "授权对象", minWidth: 120, showOverflowTooltip: true },
      {
        prop: "license_type",
        label: "类型",
        width: 88,
        formatter: (row: LicenseTable) => typeLabel(row.license_type),
      },
      {
        prop: "expire_time",
        label: "到期时间",
        minWidth: 180,
        showOverflowTooltip: true,
        formatter: (row: LicenseTable) => formatExpire(row.expire_time),
      },
      {
        prop: "status",
        label: "状态",
        width: 88,
        status: {
          0: { type: "success", text: "正常" },
          1: { type: "danger", text: "停用" },
        },
      },
      { prop: "description", label: "备注", minWidth: 140, showOverflowTooltip: true },
      {
        prop: "origin_name",
        label: "许可证文件",
        minWidth: 160,
        showOverflowTooltip: true,
        formatter: (row: LicenseTable) => row.origin_name || row.file_name || "未创建",
      },
      {
        prop: "created_time",
        label: "创建时间",
        width: 168,
        sortable: true,
        showOverflowTooltip: true,
      },
      {
        prop: "created_id",
        label: "创建人",
        minWidth: 100,
        formatter: (row: LicenseTable) => row.created_by?.name ?? "—",
      },
      {
        prop: "operation",
        label: "操作",
        width: 280,
        fixed: "right",
        align: "center",
        formatter: (row: LicenseTable) => formatOperationCell(row),
      },
    ]),
  },
});

const { dialogVisible } = useCrudDialog();
const detailFormData = ref<LicenseTable>({});

const detailItems: import("@/components/display/fa-descriptions/index.vue").DescriptionsItem[] = [
  { label: "名称", prop: "name" },
  { label: "许可证密钥", prop: "license_key", span: 3 },
  { label: "授权对象", prop: "holder" },
  {
    label: "类型",
    prop: "license_type",
    tag: {
      map: {
        trial: { type: "info", text: "试用" },
        standard: { type: "primary", text: "标准" },
        enterprise: { type: "success", text: "企业" },
      },
    },
  },
  { label: "到期时间", prop: "expire_time", slot: "expire_time" },
  {
    label: "状态",
    prop: "status",
    tag: {
      map: { "0": { type: "success", text: "正常" }, "1": { type: "danger", text: "停用" } },
    },
  },
  { label: "备注", prop: "description", span: 4 },
  { label: "许可证文件", prop: "file_name", slot: "file_name", span: 4 },
  { label: "创建人", prop: "created_by.name" },
  { label: "更新人", prop: "updated_by.name" },
  { label: "创建时间", prop: "created_time" },
  { label: "更新时间", prop: "updated_time" },
];

const dialogFormItems: FormItem[] = [
  {
    key: "name",
    label: "名称",
    type: "input",
    props: { placeholder: "请输入名称", maxlength: 64 },
  },
  {
    key: "license_key",
    label: "许可证密钥",
    type: "input",
    props: { placeholder: "留空则自动生成", maxlength: 64 },
  },
  {
    key: "holder",
    label: "授权对象",
    type: "input",
    props: { placeholder: "请输入授权对象", maxlength: 100 },
  },
  {
    key: "license_type",
    label: "类型",
    type: "select",
    props: { placeholder: "请选择类型", options: TYPE_OPTIONS },
  },
  {
    key: "expire_time",
    label: "到期时间",
    type: "datetime",
    props: {
      placeholder: "留空表示永久",
      valueFormat: "YYYY-MM-DD HH:mm:ss",
      style: "width: 100%",
      clearable: true,
    },
  },
  {
    key: "status",
    label: "状态",
    type: "radiogroup",
    props: { options: STATUS_OPTIONS },
  },
  {
    key: "description",
    label: "备注",
    type: "input",
    span: 24,
    props: {
      type: "textarea",
      rows: 3,
      maxlength: 255,
      showWordLimit: true,
      placeholder: "请输入备注",
    },
  },
  {
    key: "file_url",
    label: "许可证文件",
    span: 24,
  },
];

const formData = ref<LicenseForm>(createInitialFormData());
const rules = reactive({
  name: [{ required: true, message: "请输入名称", trigger: "blur" }],
  license_type: [{ required: true, message: "请选择类型", trigger: "change" }],
  status: [{ required: true, message: "请选择状态", trigger: "change" }],
});

const dataFormRef = ref<InstanceType<typeof FaForm> | null>(null);
const formRenderKey = ref(0);

const crud = useCrudForm<LicenseForm>({
  formData,
  initialFormData: createInitialFormData(),
  dialogVisible,
  dataFormRef,
  formRenderKey,
  detailApi: LicenseAPI.detailLicense,
  createApi: LicenseAPI.createLicense,
  updateApi: LicenseAPI.updateLicense,
  titles: { create: "新增许可证", update: "修改许可证", detail: "许可证详情" },
  detailFormData,
  onCreateSuccess: async () => {
    await refreshCreate();
  },
  onUpdateSuccess: async () => {
    await refreshUpdate();
  },
});

const { submitLoading } = crud;

async function handleOpenDialog(type: "create" | "update" | "detail", id?: number) {
  await crud.handleOpenDialog(type, id);
}

const fileUploading = ref(false);
const licenseFileUploadRef = ref<{ abort: () => void } | null>(null);

async function handleCloseDialog() {
  licenseFileUploadRef.value?.abort();
  fileUploading.value = false;
  await crud.handleCloseDialog();
}

function applyLicenseFile(info: UploadFilePath) {
  formData.value.file_path = info.file_path;
  formData.value.file_name = info.file_name;
  formData.value.origin_name = info.origin_name;
  formData.value.file_url = info.file_url;
}

function clearLicenseFile() {
  formData.value.file_path = null;
  formData.value.file_name = null;
  formData.value.origin_name = null;
  formData.value.file_url = null;
}

async function handleSubmit() {
  if (fileUploading.value) {
    ElMessage.warning("文件正在上传，请稍候");
    return;
  }
  await crud.handleSubmit();
}

function rangeOrEmpty(value: unknown) {
  return Array.isArray(value) && value.length === 2 ? value : undefined;
}

const handleSearch = async (params: LicenseSearchForm) => {
  await searchBarRef.value?.validate();
  replaceSearchParams({
    name: params.name,
    holder: params.holder,
    license_type: params.license_type,
    status: params.status,
    created_id: params.created_id ?? undefined,
    updated_id: params.updated_id ?? undefined,
    created_time: rangeOrEmpty(params.created_time),
    updated_time: rangeOrEmpty(params.updated_time),
  } as Record<string, unknown>);
  await getData();
};

const onResetSearch = async () => {
  searchForm.value = {
    name: undefined,
    holder: undefined,
    license_type: undefined,
    status: undefined,
    created_id: undefined,
    updated_id: undefined,
    created_time: [],
    updated_time: [],
  };
  await resetSearchParams();
};

/** 从 Content-Disposition 取文件名。取不到时用记录上的原始文件名。 */
function filenameFromDisposition(header: string | null, fallback: string): string {
  if (!header) return fallback;
  const match =
    header.match(/filename\*=UTF-8''([^;]+)/i) || header.match(/filename="?([^";]+)"?/i);
  if (match?.[1]) {
    try {
      return decodeURIComponent(match[1]);
    } catch {
      return fallback;
    }
  }
  return fallback;
}

function suggestedFileName(row: LicenseTable): string {
  const raw = row.origin_name || row.file_name || "license";
  return raw.replace(/[\\/:*?"<>|]/g, "_") || "license";
}

type SaveFilePicker = (options?: { suggestedName?: string }) => Promise<{
  createWritable: () => Promise<WritableStream>;
}>;

/** 浏览器原生保存框。大文件直接写入磁盘，避免整包进内存后把连接打断。 */
function getSaveFilePicker(): SaveFilePicker | undefined {
  const picker = (window as Window & { showSaveFilePicker?: SaveFilePicker }).showSaveFilePicker;
  return picker?.bind(window);
}

let licenseDownloading = false;

const downloadProgress = ref({
  visible: false,
  name: "",
  loaded: 0,
  total: 0,
  percent: null as number | null,
});

const downloadProgressText = computed(() => {
  const { loaded, total } = downloadProgress.value;
  if (total > 0) return `${formatBytes(loaded)} / ${formatBytes(total)}`;
  if (loaded > 0) return `已接收 ${formatBytes(loaded)}`;
  return "正在连接…";
});

let progressStamp = 0;

function formatBytes(size: number): string {
  if (!Number.isFinite(size) || size <= 0) return "0 B";
  if (size < 1024) return `${Math.round(size)} B`;
  const units = ["KB", "MB", "GB", "TB"];
  let value = size / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  let digits = 2;
  if (value >= 100) digits = 0;
  else if (value >= 10) digits = 1;
  return `${value.toFixed(digits)} ${units[unit]}`;
}

function resetDownloadProgress(name: string) {
  progressStamp = 0;
  downloadProgress.value = {
    visible: true,
    name,
    loaded: 0,
    total: 0,
    percent: null,
  };
}

function pushDownloadProgress(loaded: number, total: number, force = false) {
  const now = performance.now();
  const percent = total > 0 ? Math.min(100, Math.floor((loaded / total) * 100)) : null;
  const current = downloadProgress.value;
  if (!force && percent === current.percent && now - progressStamp < 100) return;
  progressStamp = now;
  current.loaded = loaded;
  current.total = total;
  current.percent = percent;
}

function finishDownloadProgress(loaded: number, total: number) {
  const resolved = total > 0 ? total : loaded;
  pushDownloadProgress(resolved, resolved, true);
  downloadProgress.value.percent = 100;
}

function responseFileSize(res: Response): number {
  const raw = res.headers.get("x-file-size") || res.headers.get("content-length");
  const size = Number(raw);
  return Number.isFinite(size) && size > 0 ? size : 0;
}

/** 包一层计数流。字节仍直接流向磁盘或浏览器，不在页面里再存一份。 */
function trackDownloadBody(res: Response): {
  stream: ReadableStream<Uint8Array> | null;
  transferred: () => { loaded: number; total: number };
} {
  const total = responseFileSize(res);
  let loaded = 0;
  pushDownloadProgress(0, total, true);
  const source = res.body;
  if (!source) return { stream: null, transferred: () => ({ loaded, total }) };

  const stream = source.pipeThrough(
    new TransformStream<Uint8Array, Uint8Array>({
      transform(chunk, controller) {
        loaded += chunk.byteLength;
        pushDownloadProgress(loaded, total);
        controller.enqueue(chunk);
      },
    })
  );
  return { stream, transferred: () => ({ loaded, total }) };
}

function holdProgressComplete() {
  return new Promise<void>((resolve) => {
    window.setTimeout(resolve, 400);
  });
}

async function readDownloadError(res: Response): Promise<string> {
  try {
    const data = (await res.json()) as { msg?: string };
    if (data?.msg) return data.msg;
  } catch {
    // 响应不是 JSON
  }
  return "下载失败，请稍后重试";
}

/** 下载这条记录上已上传的许可证文件，保存名用原始文件名。 */
async function downloadLicense(row: LicenseTable) {
  if (!hasAuth(`${PERM}:download`)) return;
  if (!row.id) return;
  if (!row.file_path && !row.origin_name && !row.file_name) {
    ElMessage.warning("暂无许可证文件");
    return;
  }
  if (licenseDownloading) {
    ElMessage.warning("文件正在下载，请稍候");
    return;
  }

  const suggested = suggestedFileName(row);
  const picker = getSaveFilePicker();
  let target: Awaited<ReturnType<SaveFilePicker>> | null = null;
  if (picker) {
    try {
      target = await picker({ suggestedName: suggested });
    } catch (error) {
      if (error instanceof DOMException && error.name === "AbortError") return;
      ElMessage.error("无法打开保存位置，请重试");
      return;
    }
  }

  licenseDownloading = true;
  resetDownloadProgress(suggested);
  try {
    const token = Auth.getAccessToken();
    const res = await fetch(`${import.meta.env.VITE_APP_BASE_API}/license/license/download/${row.id}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    });
    if (!res.ok) {
      ElMessage.error(await readDownloadError(res));
      return;
    }
    const tracked = trackDownloadBody(res);
    if (target && tracked.stream) {
      const writable = await target.createWritable();
      await tracked.stream.pipeTo(writable);
    } else if (tracked.stream) {
      const blob = await new Response(tracked.stream).blob();
      const name = filenameFromDisposition(res.headers.get("content-disposition"), suggested);
      saveAs(blob, name);
    } else {
      const blob = await res.blob();
      const name = filenameFromDisposition(res.headers.get("content-disposition"), suggested);
      saveAs(blob, name);
    }
    const transferred = tracked.transferred();
    finishDownloadProgress(transferred.loaded, transferred.total);
    await holdProgressComplete();
    downloadProgress.value.visible = false;
    ElMessage.success("下载完成");
  } catch (error) {
    downloadProgress.value.visible = false;
    if (error instanceof DOMException && error.name === "AbortError") return;
    ElMessage.error("下载失败，请稍后重试");
  } finally {
    downloadProgress.value.visible = false;
    licenseDownloading = false;
  }
}

function buildRowActions(row: LicenseTable): TableOperationAction[] {
  return [
    {
      key: "detail",
      label: "详情",
      artType: "view",
      perm: `${PERM}:detail`,
      run: () => void handleOpenDialog("detail", row.id),
    },
    {
      key: "download",
      label: "下载",
      artType: "more",
      icon: "ri:download-2-line",
      iconColor: "var(--el-color-primary)",
      perm: `${PERM}:download`,
      run: () => void downloadLicense(row),
    },
    {
      key: "edit",
      label: "编辑",
      artType: "edit",
      icon: "ri:edit-2-line",
      perm: `${PERM}:update`,
      run: () => void handleOpenDialog("update", row.id),
    },
    {
      key: "delete",
      label: "删除",
      artType: "delete",
      icon: "ri:delete-bin-4-line",
      perm: `${PERM}:delete`,
      run: () => deleteRow(row),
    },
  ];
}

function formatOperationCell(row: LicenseTable) {
  return renderTableOperationCell(buildRowActions(row), {
    maxInline: 4,
    wrapperClass: "inline-flex flex-nowrap items-center justify-center",
  });
}

async function handleAdd() {
  createLoading.value = true;
  try {
    await handleOpenDialog("create");
  } finally {
    createLoading.value = false;
  }
}

const deleteRow = async (row: LicenseTable) => {
  if (!row.id) return;
  try {
    await confirmDelete(`确定删除「${row.name ?? row.id}」吗？此操作不可恢复！`);
    await LicenseAPI.deleteLicense([row.id]);
    faTableRef.value?.elTableRef?.clearSelection();
    await refreshRemove();
  } catch {
    // 用户取消或请求失败
  }
};

async function handleBatchDelete() {
  const ids = selectedIds.value;
  if (ids.length === 0) return;
  try {
    await confirmBatchDelete(
      ids.length,
      (data.value as LicenseTable[])
        .filter((row) => ids.includes(row.id!))
        .map((row) => String(row.name ?? row.id))
    );
    batchDeleting.value = true;
    await LicenseAPI.deleteLicense(ids);
    faTableRef.value?.elTableRef?.clearSelection();
    await refreshRemove();
  } catch {
    // 用户取消或请求失败
  } finally {
    batchDeleting.value = false;
  }
}

async function handleMoreClick(value: "enable" | "disable") {
  const ids = selectedIds.value;
  if (ids.length === 0) {
    ElMessage.warning("请先在列表中勾选数据");
    return;
  }
  try {
    await confirmToggleStatus(value);
    moreLoading.value = true;
    await LicenseAPI.batchLicense({ ids, status: value === "enable" ? 0 : 1 });
    faTableRef.value?.elTableRef?.clearSelection();
    await refreshData();
  } catch {
    // 用户取消或请求失败
  } finally {
    moreLoading.value = false;
  }
}
</script>

<style scoped>
.license-download-progress {
  position: fixed;
  top: 16px;
  left: 50%;
  z-index: 10000;
  display: flex;
  gap: 10px;
  width: min(380px, calc(100vw - 32px));
  padding: 12px 14px 10px;
  pointer-events: none;
  background: var(--el-bg-color-overlay);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: var(--el-box-shadow-light);
  transform: translateX(-50%);
}

.license-download-progress__icon {
  flex-shrink: 0;
  width: 16px;
  height: 16px;
  margin-top: 2px;
  color: var(--el-color-info);
}

.license-download-progress__body {
  flex: 1;
  min-width: 0;
}

.license-download-progress__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 14px;
  line-height: 20px;
  color: var(--el-text-color-primary);
}

.license-download-progress__percent {
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
  color: var(--el-color-primary);
}

.license-download-progress__name,
.license-download-progress__meta {
  overflow: hidden;
  font-size: 12px;
  line-height: 18px;
  color: var(--el-text-color-secondary);
  text-overflow: ellipsis;
  white-space: nowrap;
}

.license-download-progress__name {
  margin-top: 2px;
}

.license-download-progress :deep(.el-progress) {
  margin: 6px 0 2px;
}

.license-download-progress__meta {
  font-variant-numeric: tabular-nums;
}
</style>
