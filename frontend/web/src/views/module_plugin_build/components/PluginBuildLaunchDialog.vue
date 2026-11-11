<!-- 插件构建前确认：选择版本变更和是否安装依赖，并预览 release.js / vsce 命令。 -->
<template>
  <FaDialog
    :model-value="modelValue"
    :title="title"
    width="760px"
    dialog-class="crud-embed-dialog"
    modal-class="crud-embed-dialog"
    form-mode="create"
    confirm-text="确认"
    @update:model-value="emit('update:modelValue', $event)"
    @cancel="emit('update:modelValue', false)"
    @close="emit('update:modelValue', false)"
    @confirm="submit"
  >
    <div v-if="config" class="launch">
      <ElDescriptions :column="2" size="small" border>
        <ElDescriptionsItem label="配置名称">{{ config.name }}</ElDescriptionsItem>
        <ElDescriptionsItem label="插件包名">{{ config.extensionName }}</ElDescriptionsItem>
        <ElDescriptionsItem label="发布渠道">{{ channelLabel(config.channel) }}</ElDescriptionsItem>
        <ElDescriptionsItem label="目标平台">{{ config.target }}</ElDescriptionsItem>
        <ElDescriptionsItem label="分支">{{ config.branch }}</ElDescriptionsItem>
        <ElDescriptionsItem label="当前版本">{{ config.currentVersion }}</ElDescriptionsItem>
      </ElDescriptions>

      <div class="mode-block">
        <span class="block-label">版本变更</span>
        <ElRadioGroup v-model="bump" class="choice-group">
          <ElRadio v-for="item in bumpChoices" :key="item.value" :value="item.value" border>
            <span class="choice">
              <span>{{ item.title }}</span>
              <span class="choice-meta">{{ item.meta }}</span>
            </span>
          </ElRadio>
        </ElRadioGroup>
        <ElInput
          v-if="bump === 'custom'"
          v-model="customVersion"
          maxlength="32"
          clearable
          placeholder="例如 0.61.0"
        />
      </div>

      <div class="mode-block">
        <span class="block-label">构建方式</span>
        <ElRadioGroup v-model="mode">
          <ElRadio value="install" border>安装依赖并打包</ElRadio>
          <ElRadio value="package" border>只打包</ElRadio>
        </ElRadioGroup>
        <p class="mode-hint">{{ modeHint }}</p>
        <p class="artifact">{{ shownArtifact }}</p>
        <pre class="command">{{ commandPreview }}</pre>
        <p class="mode-hint">
          第一行是发布入口。编译由 package:quick 里的 turbo build 完成，随后执行第二行打出 VSIX，并归档到
          scripts/package/&lt;时间戳&gt;/。
        </p>
      </div>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import FaDialog from "@/components/modal/fa-dialog/index.vue";
import {
  VERSION_PATTERN,
  artifactName,
  bumpVersion,
  channelLabel,
  releaseCommand,
  resolveVersion,
  vsceCommand,
  type PackageMode,
  type ReleaseChannel,
  type VersionBump,
} from "@/views/module_plugin_build/pluginBuild";

export interface PluginLaunchConfig {
  name: string;
  extensionName: string;
  currentVersion: string;
  channel: ReleaseChannel;
  target: string;
  branch: string;
}

export interface PluginBuildPlan {
  bump: VersionBump;
  mode: PackageMode;
  version: string;
}

const props = defineProps<{
  modelValue: boolean;
  config: PluginLaunchConfig | null;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  confirm: [plan: PluginBuildPlan];
}>();

const bump = ref<VersionBump>("patch");
const mode = ref<PackageMode>("install");
const customVersion = ref("");

const title = computed(() => (props.config ? `构建 - ${props.config.name}` : "构建"));

const bumpChoices = computed(() => {
  const raw = props.config?.currentVersion.trim() || "";
  const current = VERSION_PATTERN.test(raw) ? raw : "0.0.0";
  const custom = customVersion.value.trim();
  return [
    { value: "patch" as const, title: "小版本", meta: `${current} → ${bumpVersion(current, "patch")}` },
    { value: "minor" as const, title: "中版本", meta: `${current} → ${bumpVersion(current, "minor")}` },
    { value: "major" as const, title: "大版本", meta: `${current} → ${bumpVersion(current, "major")}` },
    { value: "custom" as const, title: "指定版本", meta: custom || "x.y.z" },
    { value: "same" as const, title: "保持不变", meta: current },
  ];
});

const resolvedVersion = computed(() => {
  if (!props.config) return null;
  return resolveVersion(props.config.currentVersion, bump.value, customVersion.value);
});

const shownVersion = computed(() => resolvedVersion.value ?? "<版本>");

const shownArtifact = computed(() => {
  if (!props.config) return "";
  return artifactName(props.config.extensionName, props.config.target, shownVersion.value);
});

const modeHint = computed(() => {
  const step =
    mode.value === "install"
      ? "先执行 npm i，再编译并打出 VSIX。"
      : "沿用已安装的依赖，直接编译并打出 VSIX。";
  const channel =
    props.config?.channel === "pre-release"
      ? "预发布会在打包期间给 package.json 加上 preview，结束后还原。"
      : "正式版按 release-version.json 的版本打包。";
  return `${step}${channel}`;
});

const commandPreview = computed(() => {
  if (!props.config) return "";
  const entry = releaseCommand(
    bump.value,
    shownVersion.value,
    props.config.channel,
    mode.value
  );
  const pack = vsceCommand(props.config.extensionName, props.config.target, shownVersion.value);
  return `${entry}\n${pack}`;
});

watch(
  () => props.modelValue,
  (visible) => {
    if (!visible) return;
    bump.value = "patch";
    mode.value = "install";
    customVersion.value = "";
  }
);

function submit() {
  const version = resolvedVersion.value;
  if (!props.config || !version) {
    ElMessage.warning("请填写 x.y.z 版本号，例如 0.61.0");
    return;
  }
  emit("confirm", { bump: bump.value, mode: mode.value, version });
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
.mode-hint,
.choice-meta {
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-secondary);
}

.mode-hint {
  margin: 0;
  font-size: 13px;
  color: var(--el-text-color-regular);
}

.artifact,
.command {
  font-family: Consolas, "Cascadia Mono", monospace;
}

.artifact {
  margin: 0;
  font-size: 13px;
  line-height: 1.5;
  color: var(--el-text-color-primary);
  word-break: break-all;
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

.choice-group {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  width: 100%;
}

.choice-group :deep(.el-radio) {
  width: 100%;
  height: auto;
  padding-top: 8px;
  padding-bottom: 8px;
  margin-right: 0;
}

.choice-group :deep(.el-radio__label) {
  flex: 1;
  min-width: 0;
}

.choice {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.choice-meta {
  font-variant-numeric: tabular-nums;
}
</style>
