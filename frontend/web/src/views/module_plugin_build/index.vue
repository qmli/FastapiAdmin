<!--
  CP 插件构建：VS Code 插件打 VSIX，对应仓库 scripts/package/release.js。
  构建配置保存插件仓库、分支、发布渠道和目标平台。
  构建时选择版本变更，以及是否先 npm i。产物为 {包名}-{平台}-{版本}.vsix。
  构建记录只保留已完成结果，状态为未发布或已发布。发布时填写产品备注。
  目录、版本和记录目前是界面预览数据。分支下拉使用虚拟列表，可搜索。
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

    <PluginBuildLaunchDialog v-model="buildVisible" :config="buildTarget" @confirm="confirmBuild" />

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
        <ElDescriptionsItem label="插件包名">{{ publishTarget.extensionName }}</ElDescriptionsItem>
        <ElDescriptionsItem label="发布渠道">{{ channelLabel(publishTarget.channel) }}</ElDescriptionsItem>
        <ElDescriptionsItem label="目标平台">{{ publishTarget.target }}</ElDescriptionsItem>
        <ElDescriptionsItem label="分支">{{ publishTarget.branch }}</ElDescriptionsItem>
        <ElDescriptionsItem label="版本号">{{ publishTarget.version }}</ElDescriptionsItem>
        <ElDescriptionsItem label="VSIX" :span="2">{{ publishTarget.artifact }}</ElDescriptionsItem>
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
import PluginBuildAPI from "@/api/module_tool/pluginBuild";
import { Plus } from "@element-plus/icons-vue";
import type { FormItem } from "@/components/forms/fa-form/index.vue";
import type { SearchFormItem } from "@/components/forms/fa-search-bar/index.vue";
import type { ColumnOption } from "@/types/component";
import FaTableHeader from "@/components/tables/fa-table-header/index.vue";
import FaTable from "@/components/tables/fa-table/index.vue";
import FaDialog from "@/components/modal/fa-dialog/index.vue";
import FaForm from "@/components/forms/fa-form/index.vue";
import PluginBuildLaunchDialog, {
  type PluginBuildPlan,
} from "@/views/module_plugin_build/components/PluginBuildLaunchDialog.vue";
import {
  EXTENSION_NAME_PATTERN,
  VERSION_PATTERN,
  artifactName,
  bumpLabel,
  channelLabel,
  channelOptions,
  modeLabel,
  targetOptions,
  type PackageMode,
  type ReleaseChannel,
  type VersionBump,
} from "@/views/module_plugin_build/pluginBuild";

defineOptions({ name: "PluginBuild" });

const PERM = {
  create: "module_plugin:plugin_build:create",
  update: "module_plugin:plugin_build:update",
  delete: "module_plugin:plugin_build:delete",
  build: "module_plugin:plugin_build:build",
  buildDelete: "module_plugin:plugin_build:build:delete",
  download: "module_plugin:plugin_build:download",
  publish: "module_plugin:plugin_build:publish",
} as const;

async function permitted(task: Promise<unknown>) {
  try {
    await task;
    return true;
  } catch {
    return false;
  }
}

type BuildStatus = "success" | "failed" | "running" | "queued" | "none";
type PublishStatus = "unpublished" | "published";

interface BuildConfig {
  id: number;
  name: string;
  remark: string;
  sourceDir: string;
  extensionName: string;
  currentVersion: string;
  channel: ReleaseChannel;
  target: string;
  branch: string;
  lastStatus: BuildStatus;
  lastBuiltAt: string;
}

interface BuildRecord {
  id: number;
  configName: string;
  extensionName: string;
  channel: ReleaseChannel;
  target: string;
  branch: string;
  bump: VersionBump;
  mode: PackageMode;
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
  extensionName: string;
  currentVersion: string;
  channel: ReleaseChannel;
  target: string;
  branch: string;
}

interface FaFormExpose {
  validate: () => Promise<boolean>;
  resetFields: () => void;
  clearValidate: () => void;
}

const publishStatusOptions = [
  { label: "未发布", value: "unpublished" },
  { label: "已发布", value: "published" },
];

function emptyForm(): ConfigForm {
  return {
    name: "",
    remark: "",
    sourceDir: "",
    extensionName: "orientais-studio-cp",
    currentVersion: "",
    channel: "pre-release",
    target: "win32-x64",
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
  for (const topic of ["package", "vsix", "webview", "release", "license", "i18n", "manifest"]) {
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
    name: "CP 插件预发布",
    remark: "日常预发布，打出可放入基座 bootstrap 的 VSIX。",
    sourceDir: "D:\\gitlab\\vscode_extension",
    extensionName: "orientais-studio-cp",
    currentVersion: "0.60.0",
    channel: "pre-release",
    target: "win32-x64",
    branch: "dev-rs1.122",
    lastStatus: "success",
    lastBuiltAt: "2026-11-04 18:26:11",
  },
  {
    id: 2,
    name: "CP 插件正式版",
    remark: "master 正式版。",
    sourceDir: "D:\\gitlab\\vscode_extension",
    extensionName: "orientais-studio-cp",
    currentVersion: "0.59.0",
    channel: "stable",
    target: "win32-x64",
    branch: "master",
    lastStatus: "none",
    lastBuiltAt: "",
  },
]);

const records = ref<BuildRecord[]>([
  {
    id: 1,
    configName: "CP 插件预发布",
    extensionName: "orientais-studio-cp",
    channel: "pre-release",
    target: "win32-x64",
    branch: "dev-rs1.122",
    bump: "patch",
    mode: "install",
    version: "0.60.0",
    artifact: "orientais-studio-cp-win32-x64-0.60.0.vsix",
    publishStatus: "unpublished",
    productRemark: "",
    duration: "4分12秒",
    builtAt: "2026-11-04 18:26:11",
    publishedAt: "",
  },
]);

const showConfigSearch = ref(true);
const showRecordSearch = ref(true);
const configLoading = ref(false);
const recordLoading = ref(false);
const configSearch = ref({ name: "", channel: "" });
const recordSearch = ref({ name: "", status: "" });
const appliedConfigSearch = ref({ name: "", channel: "" });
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
    label: "发布渠道",
    key: "channel",
    type: "select",
    props: { placeholder: "请选择发布渠道", clearable: true, options: channelOptions },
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
      placeholder: "这段说明会展示给使用该插件的用户",
    },
  },
];

const configFormItems: FormItem[] = [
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
    props: { placeholder: "插件仓库根目录，例如 D:\\gitlab\\vscode_extension", clearable: true },
  },
  {
    key: "extensionName",
    label: "插件包名",
    type: "input",
    span: 12,
    props: { placeholder: "package.json 的 name", maxlength: 64, clearable: true },
  },
  {
    key: "currentVersion",
    label: "当前版本",
    type: "input",
    span: 12,
    props: { placeholder: "release-version.json，例如 0.60.0", maxlength: 32, clearable: true },
  },
  {
    key: "channel",
    label: "发布渠道",
    type: "select",
    span: 12,
    props: { placeholder: "请选择发布渠道", options: channelOptions },
  },
  {
    key: "target",
    label: "目标平台",
    type: "select",
    span: 12,
    props: { placeholder: "请选择目标平台", options: targetOptions },
  },
  {
    key: "branch",
    label: "分支",
    span: 12,
  },
];

const rules = {
  name: [{ required: true, message: "请输入配置名称", trigger: "blur" }],
  sourceDir: [{ required: true, message: "请填写源码目录", trigger: "blur" }],
  extensionName: [
    { required: true, message: "请填写插件包名", trigger: "blur" },
    {
      pattern: EXTENSION_NAME_PATTERN,
      message: "包名只能包含字母、数字、点、下划线和短横线，且不能以符号开头",
      trigger: "blur",
    },
  ],
  currentVersion: [
    { required: true, message: "请填写当前版本", trigger: "blur" },
    { pattern: VERSION_PATTERN, message: "版本号需要是 x.y.z，例如 0.60.0", trigger: "blur" },
  ],
  channel: [{ required: true, message: "请选择发布渠道", trigger: "change" }],
  target: [{ required: true, message: "请选择目标平台", trigger: "change" }],
  branch: [{ required: true, message: "请选择分支", trigger: "change" }],
};

const publishRules = {
  remark: [{ required: true, message: "请填写产品备注，这段说明会给用户使用", trigger: "blur" }],
};

const filteredConfigs = computed(() => {
  const name = appliedConfigSearch.value.name.trim();
  const channel = appliedConfigSearch.value.channel;
  return configs.value.filter((item) => {
    if (name && !item.name.includes(name)) return false;
    if (channel && item.channel !== channel) return false;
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
    { prop: "extensionName", label: "插件包名", minWidth: 160, showOverflowTooltip: true },
    {
      prop: "channel",
      label: "发布渠道",
      width: 110,
      formatter: (row) => channelLabel(row.channel),
    },
    { prop: "target", label: "目标平台", width: 120 },
    { prop: "branch", label: "分支", minWidth: 120, showOverflowTooltip: true },
    { prop: "currentVersion", label: "当前版本", width: 110 },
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
    { prop: "extensionName", label: "插件包名", minWidth: 160, showOverflowTooltip: true },
    {
      prop: "channel",
      label: "发布渠道",
      width: 110,
      formatter: (row) => channelLabel(row.channel),
    },
    { prop: "target", label: "目标平台", width: 120 },
    { prop: "branch", label: "分支", minWidth: 120, showOverflowTooltip: true },
    {
      prop: "mode",
      label: "构建方式",
      width: 150,
      formatter: (row) => modeLabel(row.mode),
    },
    {
      prop: "version",
      label: "版本号",
      minWidth: 140,
      formatter: (row) => `${row.version} · ${bumpLabel(row.bump)}`,
    },
    { prop: "artifact", label: "VSIX", minWidth: 280, showOverflowTooltip: true },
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
      disabled: !row.artifact,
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
  if (!row.artifact) {
    ElMessage.warning("VSIX 尚未生成，不能下载");
    return;
  }
  if (!(await permitted(PluginBuildAPI.download()))) return;
  ElMessage.info(`「${row.artifact}」将在接入构建服务后下载`);
}

async function searchConfigs() {
  if (!(await permitted(PluginBuildAPI.queryConfig()))) return;
  appliedConfigSearch.value = { ...configSearch.value };
  configPage.current = 1;
}

function resetConfigSearch() {
  configSearch.value = { name: "", channel: "" };
  appliedConfigSearch.value = { name: "", channel: "" };
  configPage.current = 1;
}

async function searchRecords() {
  if (!(await permitted(PluginBuildAPI.queryConfig()))) return;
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
    await PluginBuildAPI.queryConfig();
  } catch {
    // 无查询权限时拦截器已提示
  } finally {
    configLoading.value = false;
  }
}

async function refreshRecords() {
  recordLoading.value = true;
  try {
    await PluginBuildAPI.queryConfig();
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
    extensionName: row.extensionName,
    currentVersion: row.currentVersion,
    channel: row.channel,
    target: row.target,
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
    extensionName: formData.value.extensionName.trim(),
    currentVersion: formData.value.currentVersion.trim(),
    branch: String(formData.value.branch ?? "").trim(),
  };

  if (editingId.value == null) {
    if (!(await permitted(PluginBuildAPI.createConfig()))) return;
    nextId.value += 1;
    configs.value.unshift({
      ...payload,
      id: nextId.value,
      lastStatus: "none",
      lastBuiltAt: "",
    });
    ElMessage.success("配置已创建");
  } else {
    if (!(await permitted(PluginBuildAPI.updateConfig()))) return;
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

function durationLabel(started: number) {
  const seconds = Math.max(1, Math.round((Date.now() - started) / 1000));
  return seconds < 60 ? `${seconds}秒` : `${Math.floor(seconds / 60)}分${seconds % 60}秒`;
}

function openBuild(row: BuildConfig) {
  buildTarget.value = row;
  buildVisible.value = true;
}

async function confirmBuild(plan: PluginBuildPlan) {
  const row = buildTarget.value;
  if (!row) return;
  if (!(await permitted(PluginBuildAPI.build()))) return;
  const builtAt = nowLabel();
  const started = Date.now();
  row.lastStatus = "running";
  row.lastBuiltAt = builtAt;
  buildVisible.value = false;
  ElMessage.success(`已开始${modeLabel(plan.mode)}`);
  const token = ++buildSeq;
  const timer = window.setTimeout(() => {
    buildTimers.delete(token);
    nextId.value += 1;
    records.value.unshift({
      id: nextId.value,
      configName: row.name,
      extensionName: row.extensionName,
      channel: row.channel,
      target: row.target,
      branch: row.branch,
      bump: plan.bump,
      mode: plan.mode,
      version: plan.version,
      artifact: artifactName(row.extensionName, row.target, plan.version),
      publishStatus: "unpublished",
      productRemark: "",
      duration: durationLabel(started),
      builtAt,
      publishedAt: "",
    });
    row.currentVersion = plan.version;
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
  if (!(await permitted(PluginBuildAPI.publish()))) return;

  row.publishStatus = "published";
  row.productRemark = publishForm.value.remark.trim();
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
  if (!(await permitted(PluginBuildAPI.deleteBuild()))) return;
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
  if (!(await permitted(PluginBuildAPI.deleteConfig()))) return;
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
