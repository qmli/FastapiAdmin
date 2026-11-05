<!-- 菜单路径 /module_license 的入口，页面本体是许可证文件的维护与下载 -->
<script setup lang="ts">
import LicenseDownload from "./license/index.vue";

defineOptions({
  name: "ModuleLicense",
  inheritAttrs: false,
});
</script>

<template>
  <LicenseDownload />
</template>
