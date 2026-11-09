<!-- 构建前确认：选择编译并打包或只打包，并查看插件与 cp-tools。 -->
<template>
  <FaDialog
    :model-value="modelValue"
    :title="title"
    width="880px"
    dialog-class="crud-embed-dialog"
    modal-class="crud-embed-dialog"
    form-mode="create"
    confirm-text="确认"
    @update:model-value="emit('update:modelValue', $event)"
    @cancel="emit('update:modelValue', false)"
    @close="emit('update:modelValue', false)"
    @confirm="emit('confirm', mode)"
  >
    <div v-if="config" class="launch">
      <ElDescriptions :column="2" size="small" border>
        <ElDescriptionsItem label="配置名称">{{ config.name }}</ElDescriptionsItem>
        <ElDescriptionsItem label="安装类型">{{ config.installTarget }}</ElDescriptionsItem>
        <ElDescriptionsItem label="发布渠道">{{ channel }}</ElDescriptionsItem>
        <ElDescriptionsItem label="分支">{{ config.branch }}</ElDescriptionsItem>
      </ElDescriptions>

      <div class="mode-block">
        <span class="block-label">构建方式</span>
        <ElRadioGroup v-model="mode">
          <ElRadio value="full" border>编译并打包</ElRadio>
          <ElRadio value="package" border>只打包</ElRadio>
        </ElRadioGroup>
        <p class="mode-hint">{{ modeHint }}</p>
        <pre class="command">{{ commandPreview }}</pre>
      </div>

      <div class="tools-head">
        <span>版本列表来自工具平台，缓存 5 分钟</span>
        <ElButton size="small" @click="pending('刷新版本')">刷新版本</ElButton>
      </div>

      <ElScrollbar max-height="42vh">
        <section class="tool-card">
          <header>
            <div class="title-row">
              <h3>插件安装目录</h3>
              <ElTag type="warning" effect="light">↑ v0.59.0 已就绪 · 有更新 v0.60.0</ElTag>
            </div>
            <ElButton size="small" @click="pending('打开插件目录')">打开</ElButton>
          </header>
          <code>{{ bootstrapPath }}</code>
          <p class="hint">首次启动时，这里的 VSIX 会安装到用户扩展目录。</p>
          <ul class="files">
            <li>orientais-studio-cp-win32-x64-0.59.0.vsix</li>
          </ul>
          <div class="tool-actions">
            <ElButton size="small" plain @click="pending('放入 VSIX')">放入 VSIX</ElButton>
            <ElSelect v-model="versions.bootstrap" size="small" class="version-select">
              <ElOption
                v-for="item in versionOptions.bootstrap"
                :key="item.value"
                :label="item.label"
                :value="item.value"
              />
            </ElSelect>
            <ElButton size="small" @click="pending('下载插件')">下载</ElButton>
          </div>
        </section>

        <section class="tool-card">
          <header>
            <h3>cp-tools</h3>
            <ElButton size="small" @click="pending('打开 cp-tools')">打开</ElButton>
          </header>
          <code>{{ cpToolsPath }}</code>

          <div v-for="tool in cpTools" :key="tool.id" class="tool-dir">
            <div class="title-row">
              <strong>{{ tool.title }}</strong>
              <div class="statuses">
                <ElTag
                  v-for="status in tool.statuses"
                  :key="status.text"
                  :type="status.kind === 'done' ? 'success' : 'warning'"
                  effect="light"
                >
                  {{ status.text }}
                </ElTag>
              </div>
            </div>
            <ul class="files">
              <li v-for="file in tool.files" :key="file">{{ file }}</li>
            </ul>
            <div class="tool-actions">
              <ElButton size="small" plain @click="pending(`放入 ${tool.title}`)">放入文件</ElButton>
              <ElButton size="small" @click="pending(`打开 ${tool.title}`)">打开</ElButton>
              <ElSelect
                v-for="select in tool.selects"
                :key="select.key"
                v-model="versions[select.key]"
                size="small"
                class="version-select"
              >
                <ElOption
                  v-for="item in select.options"
                  :key="item.value"
                  :label="item.label"
                  :value="item.value"
                />
              </ElSelect>
              <ElButton size="small" @click="pending(`下载 ${tool.title}`)">下载</ElButton>
            </div>
          </div>
        </section>
      </ElScrollbar>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import FaDialog from "@/components/modal/fa-dialog/index.vue";

export type BuildMode = "full" | "package";

interface LaunchConfig {
  name: string;
  sourceDir: string;
  installTarget: "user" | "system";
  channel: "standard" | "preview" | "custom";
  channelCustom: string;
  branch: string;
}

const props = defineProps<{
  modelValue: boolean;
  config: LaunchConfig | null;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  confirm: [mode: BuildMode];
}>();

type VersionKey =
  | "bootstrap"
  | "isoft_convertor"
  | "isoft_mcal_manager"
  | "isoft_nmodel_server"
  | "vscode_modules";

const versionOptions: Record<VersionKey, { value: string; label: string }[]> = {
  bootstrap: [
    { value: "0.60.0", label: "VSCode CP 插件 [ v0.60.0 ] (最新)" },
    { value: "0.59.0", label: "VSCode CP 插件 [ v0.59.0 ]" },
  ],
  isoft_convertor: [
    { value: "0.30.0", label: "isoft_convertor [ v0.30.0 ] (最新)" },
    { value: "0.29.0", label: "isoft_convertor [ v0.29.0 ]" },
  ],
  isoft_mcal_manager: [
    { value: "0.5.0", label: "isoft_mcal_manager [ v0.5.0 ] (最新)" },
    { value: "0.4.0", label: "isoft_mcal_manager [ v0.4.0 ]" },
  ],
  isoft_nmodel_server: [
    { value: "0.60.0", label: "isoft_nmodel_server [ v0.60.0 ] (最新)" },
    { value: "0.59.0", label: "isoft_nmodel_server [ v0.59.0 ]" },
  ],
  vscode_modules: [
    { value: "0.37.0", label: "业务模块 [ v0.37.0 ] (最新)" },
    { value: "0.34.0", label: "业务模块 [ v0.34.0 ]" },
  ],
};

const cpTools = [
  {
    id: "isoft_convertor",
    title: "isoft_convertor",
    statuses: [{ text: "✓ v0.30.0 已就绪 · 最新", kind: "done" as const }],
    files: ["model-convert.exe"],
    selects: [{ key: "isoft_convertor" as const, options: versionOptions.isoft_convertor }],
  },
  {
    id: "isoft_mcal_manager",
    title: "isoft_mcal_manager",
    statuses: [{ text: "✓ v0.5.0 已就绪 · 最新", kind: "done" as const }],
    files: ["McalIntergration.exe"],
    selects: [{ key: "isoft_mcal_manager" as const, options: versionOptions.isoft_mcal_manager }],
  },
  {
    id: "isoft_nmodel_server",
    title: "isoft_nmodel_server",
    statuses: [
      { text: "↑ v0.59.0 已就绪 · 有更新 v0.60.0", kind: "outdated" as const },
      { text: "↑ v0.34.0 已就绪 · 有更新 v0.37.0", kind: "outdated" as const },
    ],
    files: [
      "build_info.txt",
      "n-model-server.exe",
      "modules\\Bsw\\",
      "modules\\Common\\",
      "modules\\Iac\\",
      "modules\\Swc\\",
    ],
    selects: [
      { key: "isoft_nmodel_server" as const, options: versionOptions.isoft_nmodel_server },
      { key: "vscode_modules" as const, options: versionOptions.vscode_modules },
    ],
  },
];

const mode = ref<BuildMode>("full");
const versions = reactive<Record<VersionKey, string>>({
  bootstrap: "0.60.0",
  isoft_convertor: "0.30.0",
  isoft_mcal_manager: "0.5.0",
  isoft_nmodel_server: "0.60.0",
  vscode_modules: "0.37.0",
});

const title = computed(() => (props.config ? `构建 - ${props.config.name}` : "构建"));
const channel = computed(() => {
  if (!props.config) return "";
  return props.config.channel === "custom"
    ? props.config.channelCustom.trim() || "<渠道>"
    : props.config.channel;
});

const outputDir = computed(() => siblingOutput(props.config?.sourceDir || ""));
const bootstrapPath = computed(() =>
  outputDir.value ? joinPath(outputDir.value, "bootstrap", "extensions") : "—"
);
const cpToolsPath = computed(() =>
  outputDir.value
    ? joinPath(outputDir.value, "resources", "app", "resources", "win32", "bin", "cp-tools")
    : "—"
);

const setupCommand = computed(() => {
  const target = props.config?.installTarget || "user";
  return `npm run gulp vscode-win32-x64-${target}-setup --channel=${channel.value}`;
});

const modeHint = computed(() =>
  mode.value === "full"
    ? "先编译客户端，再打安装包。编译会清空并重建 VSCode-win32-x64，已有插件和 cp-tools 会先暂存。"
    : "不重新编译，只用已有编译输出打安装包。输出目录里需要已经有 VSCode-win32-x64。"
);

const commandPreview = computed(() => {
  if (mode.value === "package") return setupCommand.value;
  return [
    '$env:CI = "true"; npm run gulp vscode-win32-x64-min',
    "npm run gulp vscode-win32-x64-inno-updater",
    setupCommand.value,
  ].join("\n");
});

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) mode.value = "full";
  }
);

function pending(action: string) {
  ElMessage.info(`${action}将在接入构建服务后执行`);
}

function trimEdge(value: string) {
  return value.trim().replace(/[\\/]+$/, "");
}

function separatorOf(value: string) {
  return value.includes("/") && !value.includes("\\") ? "/" : "\\";
}

function joinPath(dir: string, ...parts: string[]) {
  return [trimEdge(dir), ...parts].filter(Boolean).join(separatorOf(dir));
}

function siblingOutput(sourceDir: string) {
  const normalized = trimEdge(sourceDir);
  const index = Math.max(normalized.lastIndexOf("\\"), normalized.lastIndexOf("/"));
  if (index <= 0) return "";
  return joinPath(normalized.slice(0, index), "VSCode-win32-x64");
}
</script>

<style lang="scss" scoped>
.launch {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.mode-block {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.block-label,
.tools-head span,
.hint {
  font-size: 12px;
  line-height: 1.4;
  color: var(--el-text-color-secondary);
}

.mode-hint {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--el-text-color-regular);
}

.command,
.files li,
.tool-card code {
  font-family: Consolas, "Cascadia Mono", monospace;
}

.command {
  padding: 8px 10px;
  margin: 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
  word-break: break-all;
  white-space: pre-wrap;
  background: var(--el-fill-color-light);
  border-radius: 6px;
}

.tools-head,
.tool-card header,
.title-row,
.tool-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.tools-head,
.tool-card header,
.title-row {
  justify-content: space-between;
}

.tool-card {
  padding: 12px;
  border: 1px solid var(--default-border);
  border-radius: 8px;
}

.tool-card + .tool-card {
  margin-top: 12px;
}

.tool-card h3,
.tool-dir strong {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
}

.tool-card code {
  display: block;
  margin-top: 8px;
  font-size: 12px;
  line-height: 1.5;
  word-break: break-all;
}

.hint {
  margin: 6px 0 0;
}

.files {
  padding: 0;
  margin: 8px 0 0;
  list-style: none;
}

.files li {
  font-size: 12px;
  line-height: 1.6;
  color: var(--el-text-color-regular);
}

.tool-actions {
  flex-wrap: wrap;
  margin-top: 8px;
}

.version-select {
  flex: 1 1 180px;
  min-width: 0;
}

.tool-dir {
  padding-top: 12px;
  margin-top: 12px;
  border-top: 1px solid var(--default-border);
}

.statuses {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  justify-content: flex-end;
}
</style>
