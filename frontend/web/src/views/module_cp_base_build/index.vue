<!--
  CP 基座构建：按后台列表页组织。
  构建配置可新建。构建记录只保留已完成结果，没有进度，状态为未发布或已发布。
  发布时填写产品备注，备注给使用该安装包的用户查看。操作可下载安装包。
  目录和记录目前是界面预览数据。操作先请求后端权限接口，通过后才改本地预览。
  分支从预览目录动态加载，下拉使用虚拟列表，可搜索。
-->
<template>
  <div class="fa-full-height">
    <ElTabs v-model="activeTab" class="fa-tabs-fill">
      <ElTabPane label="构建配置" name="config">
        <div class="tab-pane-body">
          <FaSearchBar
            v-show="showConfigSearch"
            v-model="configSearch"
            :items="configSearchItems"
            :is-expand="false"
            :show-expand="false"
            :show-reset="true"
            :show-search="true"
            @search="searchConfigs"
            @reset="resetConfigSearch"
          />

          <ElCard class="fa-table-card" :style="{ 'margin-top': showConfigSearch ? '12px' : '0' }">
            <FaTableHeader
              v-model:columns="configColumnChecks"
              v-model:showSearchBar="showConfigSearch"
              :loading="configLoading"
              @refresh="refreshConfigs"
            >
              <template #left>
                <ElButton v-hasPerm="PERM.create" type="primary" @click="openCreate">
                  <ElIcon><Plus /></ElIcon>
                  新建配置
                </ElButton>
              </template>
            </FaTableHeader>

            <FaTable
              row-key="id"
              :loading="configLoading"
              :data="configPageRows"
              :columns="configColumns"
              :pagination="configPagination"
              disable-row-drag
              @pagination:size-change="onConfigSize"
              @pagination:current-change="onConfigPage"
            />
          </ElCard>
        </div>
      </ElTabPane>

      <ElTabPane label="构建记录" name="record">
        <div class="tab-pane-body">
          <FaSearchBar
            v-show="showRecordSearch"
            v-model="recordSearch"
            :items="recordSearchItems"
            :is-expand="false"
            :show-expand="false"
            :show-reset="true"
            :show-search="true"
            @search="searchRecords"
            @reset="resetRecordSearch"
          />

          <ElCard class="fa-table-card" :style="{ 'margin-top': showRecordSearch ? '12px' : '0' }">
            <FaTableHeader
              v-model:columns="recordColumnChecks"
              v-model:showSearchBar="showRecordSearch"
              :loading="recordLoading"
              @refresh="refreshRecords"
            />

            <FaTable
              row-key="id"
              :loading="recordLoading"
              :data="recordPageRows"
              :columns="recordColumns"
              :pagination="recordPagination"
              disable-row-drag
              @pagination:size-change="onRecordSize"
              @pagination:current-change="onRecordPage"
            />
          </ElCard>
        </div>
      </ElTabPane>
    </ElTabs>

    <FaDialog
      v-model="dialogVisible.visible"
      :title="dialogVisible.title"
      width="720px"
      dialog-class="crud-embed-dialog"
      modal-class="crud-embed-dialog"
      :form-mode="dialogVisible.type"
      @cancel="closeConfigDialog"
      @close="closeConfigDialog"
      @confirm="submitConfig"
    >
      <FaForm
        :key="formRenderKey"
        ref="configFormRef"
        v-model="formData"
        :items="configFormItems"
        :rules="rules"
        label-suffix=":"
        :label-width="108"
        label-position="right"
        :span="24"
        :gutter="16"
        :show-reset="false"
        :show-submit="false"
        class="crud-dialog-art-form"
      >
        <template #branch>
          <ElSelectV2
            v-model="formData.branch"
            class="branch-select"
            filterable
            remote
            remote-show-suffix
            clearable
            :options="branchOptions"
            :loading="branchLoading"
            :debounce="200"
            :remote-method="searchBranches"
            placeholder="搜索分支，如 dev-rs1.122"
            no-data-text="没有匹配的分支"
          />
        </template>
      </FaForm>
    </FaDialog>

    <BuildLaunchDialog v-model="buildVisible" :config="buildTarget" @confirm="confirmBuild" />

    <FaDialog
      v-model="publishVisible"
      title="发布"
      width="640px"
      dialog-class="crud-embed-dialog"
      modal-class="crud-embed-dialog"
      form-mode="create"
      confirm-text="发布"
      @cancel="closePublish"
      @close="closePublish"
      @confirm="submitPublish"
    >
      <ElDescriptions v-if="publishTarget" :column="2" size="small" border class="publish-summary">
        <ElDescriptionsItem label="配置名称">{{ publishTarget.configName }}</ElDescriptionsItem>
        <ElDescriptionsItem label="安装类型">{{ publishTarget.installTarget }}</ElDescriptionsItem>
        <ElDescriptionsItem label="发布渠道">{{ publishTarget.channel }}</ElDescriptionsItem>
        <ElDescriptionsItem label="分支">{{ publishTarget.branch }}</ElDescriptionsItem>
        <ElDescriptionsItem label="版本号">{{ publishTarget.version }}</ElDescriptionsItem>
        <ElDescriptionsItem label="安装包" :span="2">{{ publishTarget.artifact }}</ElDescriptionsItem>
      </ElDescriptions>
      <FaForm
        :key="publishFormKey"
        ref="publishFormRef"
        v-model="publishForm"
        :items="publishFormItems"
        :rules="publishRules"
        label-suffix=":"
        :label-width="96"
        label-position="right"
        :span="24"
        :gutter="16"
        :show-reset="false"
        :show-submit="false"
        class="crud-dialog-art-form"
      />
    </FaDialog>
  </div>
</template>

<script setup lang="ts">
import { renderTableOperationCell, resolveStatusColumns, type TableOperationAction } from "@utils";
import CpBaseBuildAPI from "@/api/module_tool/cpBaseBuild";
import { Plus } from "@element-plus/icons-vue";
import type { FormItem } from "@/components/forms/fa-form/index.vue";
import type { SearchFormItem } from "@/components/forms/fa-search-bar/index.vue";
import type { ColumnOption } from "@/types/component";
import FaTableHeader from "@/components/tables/fa-table-header/index.vue";
import FaTable from "@/components/tables/fa-table/index.vue";
import FaDialog from "@/components/modal/fa-dialog/index.vue";
import FaForm from "@/components/forms/fa-form/index.vue";
import BuildLaunchDialog, {
  type BuildMode,
} from "@/views/module_cp_base_build/components/BuildLaunchDialog.vue";

defineOptions({ name: "CpBaseBuild" });

const PERM = {
  create: "module_tool:cp_base_build:create",
  update: "module_tool:cp_base_build:update",
  delete: "module_tool:cp_base_build:delete",
  build: "module_tool:cp_base_build:build",
  buildDelete: "module_tool:cp_base_build:build:delete",
  download: "module_tool:cp_base_build:download",
  publish: "module_tool:cp_base_build:publish",
} as const;

async function permitted(task: Promise<unknown>) {
  try {
    await task;
    return true;
  } catch {
    return false;
  }
}

type InstallTarget = "user" | "system";
type ChannelPreset = "standard" | "preview" | "custom";
type BuildStatus = "success" | "failed" | "running" | "queued" | "none";
type PublishStatus = "unpublished" | "published";

interface BuildConfig {
  id: number;
  name: string;
  remark: string;
  sourceDir: string;
  installTarget: InstallTarget;
  channel: ChannelPreset;
  channelCustom: string;
  branch: string;
  lastStatus: BuildStatus;
  lastBuiltAt: string;
}

interface BuildRecord {
  id: number;
  configName: string;
  installTarget: InstallTarget;
  channel: string;
  branch: string;
  mode: BuildMode;
  version: string;
  artifact: string;
  publishStatus: PublishStatus;
  productRemark: string;
  duration: string;
  builtAt: string;
  publishedAt: string;
}

interface ConfigForm {
  name: string;
  remark: string;
  sourceDir: string;
  installTarget: InstallTarget;
  channel: ChannelPreset;
  channelCustom: string;
  branch: string;
}

interface FaFormExpose {
  validate: () => Promise<boolean>;
  resetFields: () => void;
  clearValidate: () => void;
}

const CHANNEL_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

const installTargetOptions = [
  { label: "user", value: "user" },
  { label: "system", value: "system" },
];

const channelOptions = [
  { label: "standard", value: "standard" },
  { label: "preview", value: "preview" },
  { label: "自定义", value: "custom" },
];

const publishStatusOptions = [
  { label: "未发布", value: "unpublished" },
  { label: "已发布", value: "published" },
];

function channelOf(row: Pick<BuildConfig, "channel" | "channelCustom">) {
  return row.channel === "custom" ? row.channelCustom.trim() : row.channel;
}

function emptyForm(): ConfigForm {
  return {
    name: "",
    remark: "",
    sourceDir: "",
    installTarget: "user",
    channel: "preview",
    channelCustom: "",
    branch: "",
  };
}

const activeTab = ref("config");
const nextId = ref(3);
const editingId = ref<number>();
const formRenderKey = ref(0);
const configFormRef = ref<FaFormExpose>();
const formData = ref<ConfigForm>(emptyForm());
const { dialogVisible, openDialog, closeDialog } = useCrudDialog();

interface BranchOption {
  label: string;
  value: string;
}

const branchCatalog = buildBranchCatalog();
const branchOptions = ref<BranchOption[]>([]);
const branchLoading = ref(false);
let branchRequest = 0;

function buildBranchCatalog(): BranchOption[] {
  const pinned = ["master", "main", "develop", "release", "dev-rs1.122"];
  const names = new Set<string>(pinned);
  for (let series = 1; series <= 4; series += 1) {
    for (let rev = 80; rev <= 140; rev += 1) {
      names.add(`dev-rs${series}.${rev}`);
    }
  }
  for (const topic of [
    "login",
    "build",
    "package",
    "updater",
    "license",
    "menu",
    "i18n",
    "theme",
    "installer",
  ]) {
    names.add(`feature/${topic}`);
    names.add(`hotfix/${topic}`);
  }
  const rest = [...names]
    .filter((name) => !pinned.includes(name))
    .sort((a, b) => a.localeCompare(b, "en"));
  return [...pinned, ...rest].map((name) => ({ label: name, value: name }));
}

function searchBranches(query: string) {
  const token = ++branchRequest;
  branchLoading.value = true;
  const keyword = query.trim().toLowerCase();
  window.setTimeout(() => {
    if (token !== branchRequest) return;
    const matched = keyword
      ? branchCatalog.filter((item) => item.value.toLowerCase().includes(keyword))
      : branchCatalog;
    const current = String(formData.value.branch ?? "").trim();
    if (!keyword && current && !matched.some((item) => item.value === current)) {
      branchOptions.value = [{ label: current, value: current }, ...matched];
    } else {
      branchOptions.value = matched;
    }
    branchLoading.value = false;
  }, 120);
}

function resetBranchOptions(current = "") {
  branchRequest += 1;
  branchLoading.value = false;
  const name = current.trim();
  branchOptions.value = name ? [{ label: name, value: name }] : [];
}

const configs = ref<BuildConfig[]>([
  {
    id: 1,
    name: "preview 日常包",
    remark: "日常预览渠道，安装到当前用户。",
    sourceDir: "D:\\gitlab\\orientaiscode",
    installTarget: "user",
    channel: "preview",
    channelCustom: "",
    branch: "dev-rs1.122",
    lastStatus: "success",
    lastBuiltAt: "2026-11-04 22:08:48",
  },
  {
    id: 2,
    name: "standard 系统包",
    remark: "标准渠道，安装到本机所有用户。",
    sourceDir: "D:\\gitlab\\orientaiscode",
    installTarget: "system",
    channel: "standard",
    channelCustom: "",
    branch: "master",
    lastStatus: "none",
    lastBuiltAt: "",
  },
]);

const records = ref<BuildRecord[]>([
  {
    id: 1,
    configName: "preview 日常包",
    installTarget: "user",
    channel: "preview",
    branch: "dev-rs1.122",
    mode: "full",
    version: "v1.1.0",
    artifact: "orientais_studio_cp_setup_v1.1.0_preview_20261104.exe",
    publishStatus: "unpublished",
    productRemark: "",
    duration: "6分25秒",
    builtAt: "2026-11-04 22:08:48",
    publishedAt: "",
  },
]);

const showConfigSearch = ref(true);
const showRecordSearch = ref(true);
const configLoading = ref(false);
const recordLoading = ref(false);
const configSearch = ref({ name: "", installTarget: "" });
const recordSearch = ref({ name: "", status: "" });
const appliedConfigSearch = ref({ name: "", installTarget: "" });
const appliedRecordSearch = ref({ name: "", status: "" });
const configPage = reactive({ current: 1, size: 10 });
const recordPage = reactive({ current: 1, size: 10 });
const buildTimers = new Map<number, number>();
let buildSeq = 0;

const configSearchItems: SearchFormItem[] = [
  {
    label: "配置名称",
    key: "name",
    type: "input",
    props: { placeholder: "请输入配置名称", clearable: true },
  },
  {
    label: "安装类型",
    key: "installTarget",
    type: "select",
    props: { placeholder: "请选择安装类型", clearable: true, options: installTargetOptions },
  },
];

const recordSearchItems: SearchFormItem[] = [
  {
    label: "配置名称",
    key: "name",
    type: "input",
    props: { placeholder: "请输入配置名称", clearable: true },
  },
  {
    label: "状态",
    key: "status",
    type: "select",
    props: { placeholder: "请选择状态", clearable: true, options: publishStatusOptions },
  },
];

const publishFormItems: FormItem[] = [
  {
    key: "remark",
    label: "产品备注",
    type: "input",
    span: 24,
    props: {
      type: "textarea",
      rows: 4,
      maxlength: 500,
      showWordLimit: true,
      placeholder: "这段说明会展示给使用该产品的用户",
    },
  },
];

const configFormItems = computed<FormItem[]>(() => [
  {
    key: "name",
    label: "配置名称",
    type: "input",
    span: 24,
    props: { placeholder: "请输入配置名称", maxlength: 64, clearable: true },
  },
  {
    key: "remark",
    label: "备注说明",
    type: "input",
    span: 24,
    props: {
      type: "textarea",
      rows: 3,
      maxlength: 500,
      showWordLimit: true,
      placeholder: "请输入配置备注说明",
    },
  },
  {
    key: "sourceDir",
    label: "源码目录",
    type: "input",
    span: 24,
    props: { placeholder: "orientaiscode 源码根目录", clearable: true },
  },
  {
    key: "installTarget",
    label: "安装类型",
    type: "select",
    span: 12,
    props: { placeholder: "请选择安装类型", options: installTargetOptions },
  },
  {
    key: "channel",
    label: "发布渠道",
    type: "select",
    span: 12,
    props: { placeholder: "请选择发布渠道", options: channelOptions },
  },
  {
    key: "channelCustom",
    label: "渠道名称",
    type: "input",
    span: 12,
    hidden: formData.value.channel !== "custom",
    props: { placeholder: "字母、数字、点、下划线或短横线", maxlength: 64 },
  },
  {
    key: "branch",
    label: "分支",
    span: 12,
  },
]);

const rules = {
  name: [{ required: true, message: "请输入配置名称", trigger: "blur" }],
  sourceDir: [{ required: true, message: "请填写源码目录", trigger: "blur" }],
  installTarget: [{ required: true, message: "请选择安装类型", trigger: "change" }],
  channel: [{ required: true, message: "请选择发布渠道", trigger: "change" }],
  branch: [{ required: true, message: "请选择分支", trigger: "change" }],
  channelCustom: [
    {
      validator: (_rule: unknown, value: string, callback: (error?: Error) => void) => {
        if (formData.value.channel !== "custom") {
          callback();
          return;
        }
        const text = String(value ?? "").trim();
        if (!text) {
          callback(new Error("请填写渠道名称"));
          return;
        }
        if (!CHANNEL_PATTERN.test(text)) {
          callback(new Error("渠道只能包含字母、数字、点、下划线和短横线，且不能以符号开头"));
          return;
        }
        callback();
      },
      trigger: "blur",
    },
  ],
};

const publishRules = {
  remark: [{ required: true, message: "请填写产品备注，这段说明会给用户使用", trigger: "blur" }],
};

const filteredConfigs = computed(() => {
  const name = appliedConfigSearch.value.name.trim();
  const target = appliedConfigSearch.value.installTarget;
  return configs.value.filter((item) => {
    if (name && !item.name.includes(name)) return false;
    if (target && item.installTarget !== target) return false;
    return true;
  });
});

const filteredRecords = computed(() => {
  const name = appliedRecordSearch.value.name.trim();
  const status = appliedRecordSearch.value.status;
  return records.value.filter((item) => {
    if (name && !item.configName.includes(name)) return false;
    if (status && item.publishStatus !== status) return false;
    return true;
  });
});

const configPageRows = computed(() => pageSlice(filteredConfigs.value, configPage));
const recordPageRows = computed(() => pageSlice(filteredRecords.value, recordPage));
const configPagination = computed(() => ({
  current: configPage.current,
  size: configPage.size,
  total: filteredConfigs.value.length,
}));
const recordPagination = computed(() => ({
  current: recordPage.current,
  size: recordPage.size,
  total: filteredRecords.value.length,
}));

function pageSlice<T>(rows: T[], page: { current: number; size: number }) {
  const start = (page.current - 1) * page.size;
  return rows.slice(start, start + page.size);
}

function visibleColumns<T>(checks: ColumnOption<T>[]) {
  return checks.filter((col) => col.visible !== false && col.checked !== false);
}

const configColumnChecks = ref<ColumnOption<BuildConfig>[]>(
  resolveStatusColumns<BuildConfig>(() => [
    { type: "globalIndex", prop: "__index__", width: 56, label: "序号" },
    { prop: "name", label: "配置名称", minWidth: 140, showOverflowTooltip: true },
    {
      prop: "remark",
      label: "备注说明",
      minWidth: 180,
      showOverflowTooltip: true,
      formatter: (row) => row.remark || "—",
    },
    { prop: "installTarget", label: "安装类型", width: 100 },
    {
      prop: "channel",
      label: "发布渠道",
      width: 110,
      formatter: (row) => channelOf(row) || "—",
    },
    { prop: "branch", label: "分支", minWidth: 120, showOverflowTooltip: true },
    { prop: "sourceDir", label: "源码目录", minWidth: 200, showOverflowTooltip: true },
    {
      prop: "lastStatus",
      label: "最近状态",
      width: 100,
      status: {
        success: { type: "success", text: "成功" },
        failed: { type: "danger", text: "失败" },
        running: { type: "warning", text: "进行中" },
        queued: { type: "info", text: "排队" },
        none: { type: "info", text: "未构建" },
      },
    },
    {
      prop: "lastBuiltAt",
      label: "最近构建",
      width: 168,
      formatter: (row) => row.lastBuiltAt || "—",
    },
    {
      prop: "operation",
      label: "操作",
      width: 220,
      fixed: "right",
      align: "center",
      formatter: (row) => renderConfigOperation(row),
    },
  ])()
);
const configColumns = computed(() => visibleColumns(configColumnChecks.value));

const recordColumnChecks = ref<ColumnOption<BuildRecord>[]>(
  resolveStatusColumns<BuildRecord>(() => [
    { type: "globalIndex", prop: "__index__", width: 56, label: "序号" },
    { prop: "configName", label: "配置名称", minWidth: 140, showOverflowTooltip: true },
    { prop: "installTarget", label: "安装类型", width: 100 },
    { prop: "channel", label: "发布渠道", width: 110 },
    { prop: "branch", label: "分支", minWidth: 120, showOverflowTooltip: true },
    {
      prop: "mode",
      label: "构建方式",
      width: 120,
      formatter: (row) => modeText(row.mode),
    },
    { prop: "version", label: "版本号", width: 110 },
    { prop: "artifact", label: "安装包", minWidth: 220, showOverflowTooltip: true },
    {
      prop: "publishStatus",
      label: "状态",
      width: 100,
      status: {
        unpublished: { type: "info", text: "未发布" },
        published: { type: "success", text: "已发布" },
      },
    },
    { prop: "duration", label: "耗时", width: 100 },
    { prop: "builtAt", label: "构建时间", width: 168 },
    {
      prop: "operation",
      label: "操作",
      width: 168,
      fixed: "right",
      align: "center",
      formatter: (row) => renderRecordOperation(row),
    },
  ])()
);
const recordColumns = computed(() => visibleColumns(recordColumnChecks.value));

function renderConfigOperation(row: BuildConfig) {
  const actions: TableOperationAction[] = [
    { key: "edit", label: "编辑", artType: "edit", perm: PERM.update, run: () => openEdit(row) },
    {
      key: "build",
      label: "构建",
      artType: "more",
      icon: "ri:play-circle-line",
      iconColor: "var(--el-color-primary)",
      perm: PERM.build,
      run: () => openBuild(row),
    },
    { key: "delete", label: "删除", artType: "delete", perm: PERM.delete, run: () => removeConfig(row) },
  ];
  return renderTableOperationCell(actions, {
    wrapperClass: "inline-flex flex-nowrap items-center justify-center gap-1",
  });
}

function renderRecordOperation(row: BuildRecord) {
  const actions: TableOperationAction[] = [
    {
      key: "download",
      label: "下载",
      artType: "more",
      icon: "ri:download-2-line",
      iconColor: "var(--el-color-primary)",
      perm: PERM.download,
      disabled: !row.artifact || row.artifact === "—",
      run: () => downloadRecord(row),
    },
  ];
  if (row.publishStatus !== "published") {
    actions.push({
      key: "publish",
      label: "发布",
      artType: "more",
      icon: "ri:send-plane-line",
      iconColor: "var(--el-color-primary)",
      perm: PERM.publish,
      run: () => openPublish(row),
    });
  }
  actions.push({
    key: "delete",
    label: "删除",
    artType: "delete",
    perm: PERM.buildDelete,
    run: () => removeRecord(row),
  });
  return renderTableOperationCell(actions, {
    wrapperClass: "inline-flex flex-nowrap items-center justify-center gap-1",
  });
}

async function downloadRecord(row: BuildRecord) {
  if (!row.artifact || row.artifact === "—") {
    ElMessage.warning("安装包尚未生成，不能下载");
    return;
  }
  if (!(await permitted(CpBaseBuildAPI.download()))) return;
  ElMessage.info(`「${row.artifact}」将在接入构建服务后下载`);
}

async function searchConfigs() {
  if (!(await permitted(CpBaseBuildAPI.queryConfig()))) return;
  appliedConfigSearch.value = { ...configSearch.value };
  configPage.current = 1;
}

function resetConfigSearch() {
  configSearch.value = { name: "", installTarget: "" };
  appliedConfigSearch.value = { name: "", installTarget: "" };
  configPage.current = 1;
}

async function searchRecords() {
  if (!(await permitted(CpBaseBuildAPI.queryConfig()))) return;
  appliedRecordSearch.value = { ...recordSearch.value };
  recordPage.current = 1;
}

function resetRecordSearch() {
  recordSearch.value = { name: "", status: "" };
  appliedRecordSearch.value = { name: "", status: "" };
  recordPage.current = 1;
}

function onConfigSize(size: number) {
  configPage.size = size;
  configPage.current = 1;
}

function onConfigPage(current: number) {
  configPage.current = current;
}

function onRecordSize(size: number) {
  recordPage.size = size;
  recordPage.current = 1;
}

function onRecordPage(current: number) {
  recordPage.current = current;
}

watch(filteredConfigs, (rows) => clampPage(configPage, rows.length));
watch(filteredRecords, (rows) => clampPage(recordPage, rows.length));

function clampPage(page: { current: number; size: number }, total: number) {
  const max = Math.max(1, Math.ceil(total / page.size));
  if (page.current > max) page.current = max;
}

async function refreshConfigs() {
  configLoading.value = true;
  try {
    await CpBaseBuildAPI.queryConfig();
  } catch {
    // 无查询权限时拦截器已提示
  } finally {
    configLoading.value = false;
  }
}

async function refreshRecords() {
  recordLoading.value = true;
  try {
    await CpBaseBuildAPI.queryConfig();
  } catch {
    // 无查询权限时拦截器已提示
  } finally {
    recordLoading.value = false;
  }
}

function openCreate() {
  editingId.value = undefined;
  formData.value = emptyForm();
  resetBranchOptions();
  formRenderKey.value += 1;
  openDialog("create", "新建配置");
}

function openEdit(row: BuildConfig) {
  editingId.value = row.id;
  formData.value = {
    name: row.name,
    remark: row.remark,
    sourceDir: row.sourceDir,
    installTarget: row.installTarget,
    channel: row.channel,
    channelCustom: row.channelCustom,
    branch: row.branch,
  };
  resetBranchOptions(row.branch);
  formRenderKey.value += 1;
  openDialog("update", "编辑配置");
}

function closeConfigDialog() {
  closeDialog();
  configFormRef.value?.clearValidate();
}

async function submitConfig() {
  const form = configFormRef.value;
  if (!form) return;
  const valid = await form.validate().catch(() => false);
  if (!valid) return;

  const payload = {
    ...formData.value,
    name: formData.value.name.trim(),
    remark: formData.value.remark.trim(),
    sourceDir: formData.value.sourceDir.trim(),
    channelCustom: formData.value.channel === "custom" ? formData.value.channelCustom.trim() : "",
    branch: String(formData.value.branch ?? "").trim(),
  };

  if (editingId.value == null) {
    if (!(await permitted(CpBaseBuildAPI.createConfig()))) return;
    nextId.value += 1;
    configs.value.unshift({
      ...payload,
      id: nextId.value,
      lastStatus: "none",
      lastBuiltAt: "",
    });
    ElMessage.success("配置已创建");
  } else {
    if (!(await permitted(CpBaseBuildAPI.updateConfig()))) return;
    const target = configs.value.find((item) => item.id === editingId.value);
    if (target) Object.assign(target, payload);
    ElMessage.success("配置已保存");
  }
  closeConfigDialog();
}

function nowLabel() {
  const date = new Date();
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

const buildVisible = ref(false);
const buildTarget = ref<BuildConfig | null>(null);
const publishVisible = ref(false);
const publishTarget = ref<BuildRecord | null>(null);
const publishFormRef = ref<FaFormExpose>();
const publishFormKey = ref(0);
const publishForm = ref({ remark: "" });

function modeText(mode?: string) {
  return mode === "package" ? "只打包" : "编译并打包";
}

const PRODUCT_VERSION = "v1.1.0";

function artifactName(row: BuildConfig) {
  const channel = channelOf(row);
  const day = nowLabel().slice(0, 10).replace(/-/g, "");
  return `orientais_studio_cp_setup_${PRODUCT_VERSION}_${channel}_${day}.exe`;
}

function durationLabel(started: number) {
  const seconds = Math.max(1, Math.round((Date.now() - started) / 1000));
  return seconds < 60 ? `${seconds}秒` : `${Math.floor(seconds / 60)}分${seconds % 60}秒`;
}

function openBuild(row: BuildConfig) {
  buildTarget.value = row;
  buildVisible.value = true;
}

async function confirmBuild(mode: BuildMode) {
  const row = buildTarget.value;
  if (!row) return;
  if (!(await permitted(CpBaseBuildAPI.build()))) return;
  const builtAt = nowLabel();
  const way = modeText(mode);
  const started = Date.now();
  row.lastStatus = "running";
  row.lastBuiltAt = builtAt;
  buildVisible.value = false;
  ElMessage.success(`已开始${way}`);
  const token = ++buildSeq;
  const timer = window.setTimeout(() => {
    buildTimers.delete(token);
    nextId.value += 1;
    records.value.unshift({
      id: nextId.value,
      configName: row.name,
      installTarget: row.installTarget,
      channel: channelOf(row),
      branch: row.branch,
      mode,
      version: PRODUCT_VERSION,
      artifact: artifactName(row),
      publishStatus: "unpublished",
      productRemark: "",
      duration: durationLabel(started),
      builtAt,
      publishedAt: "",
    });
    row.lastStatus = "success";
    activeTab.value = "record";
    recordPage.current = 1;
    ElMessage.success("构建完成，状态为未发布，可在操作中发布或下载");
  }, 1200);
  buildTimers.set(token, timer);
}

function openPublish(row: BuildRecord) {
  if (row.publishStatus === "published") return;
  publishTarget.value = row;
  publishForm.value = { remark: "" };
  publishFormKey.value += 1;
  publishVisible.value = true;
}

function closePublish() {
  publishVisible.value = false;
  publishFormRef.value?.clearValidate();
}

async function submitPublish() {
  const form = publishFormRef.value;
  const row = publishTarget.value;
  if (!form || !row || row.publishStatus === "published") return;
  const valid = await form.validate().catch(() => false);
  if (!valid) return;

  if (!(await permitted(CpBaseBuildAPI.publish()))) return;
  const remark = publishForm.value.remark.trim();
  row.publishStatus = "published";
  row.productRemark = remark;
  row.publishedAt = nowLabel();
  publishVisible.value = false;
  ElMessage.success("已发布，产品备注已提供给用户");
}

onUnmounted(() => {
  buildTimers.forEach((timer) => window.clearTimeout(timer));
  buildTimers.clear();
});

async function removeRecord(row: BuildRecord) {
  try {
    await ElMessageBox.confirm(`确定删除构建记录「${row.configName}」吗？`, "提示", {
      type: "warning",
      confirmButtonText: "删除",
      cancelButtonText: "取消",
    });
  } catch {
    return;
  }
  if (!(await permitted(CpBaseBuildAPI.deleteBuild()))) return;
  records.value = records.value.filter((item) => item.id !== row.id);
  if (publishTarget.value?.id === row.id) publishVisible.value = false;
  ElMessage.success("记录已删除");
}

async function removeConfig(row: BuildConfig) {
  try {
    await ElMessageBox.confirm(`确定删除配置「${row.name}」吗？`, "提示", {
      type: "warning",
      confirmButtonText: "删除",
      cancelButtonText: "取消",
    });
  } catch {
    return;
  }
  if (!(await permitted(CpBaseBuildAPI.deleteConfig()))) return;
  configs.value = configs.value.filter((item) => item.id !== row.id);
  ElMessage.success("配置已删除");
}
</script>

<style lang="scss" scoped>
.tab-pane-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.publish-summary {
  padding: 16px 16px 0;
}

.branch-select {
  width: 100%;
}
</style>
