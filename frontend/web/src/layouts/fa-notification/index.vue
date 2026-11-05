<!-- 通知组件 -->
<template>
  <div
    class="fa-notification-panel fa-card-sm shadow-xl! flex flex-col"
    :style="{
      transform: show ? 'scaleY(1)' : 'scaleY(0.9)',
      opacity: show ? 1 : 0,
    }"
    v-show="visible"
    @click.stop
  >
    <div class="flex-cb px-3.5 mt-3.5 shrink-0">
      <span class="text-base font-medium text-g-800">{{ $t("notice.title") }}</span>
    </div>

    <ElScrollbar class="flex-1 min-h-0 overflow-y-scroll scrollbar-thin">
      <ul>
        <li
          v-for="item in noticeList"
          :key="item.id ?? `${item.title}-${item.time}`"
          class="box-border flex-c px-3.5 py-3.5 c-p last:border-b-0 hover:bg-g-200/60"
          @click="handleOpenNotice(item)"
        >
          <div
            class="size-9 leading-9 text-center rounded-lg flex-cc"
            :class="item.type === 2 ? 'bg-warning/12 text-warning' : 'bg-theme/12 text-theme'"
          >
            <FaSvgIcon class="text-lg bg-transparent!" :icon="getNoticeIcon(item.type)" />
          </div>
          <div class="w-[calc(100%-45px)] ml-3.5">
            <h4
              class="text-sm leading-5.5"
              :class="item.read ? 'font-normal text-g-500' : 'font-medium text-g-900'"
            >
              {{ item.title }}
            </h4>
            <p class="mt-1.5 text-xs text-g-500">{{ item.time }}</p>
          </div>
          <span v-if="item.read" class="ml-2 shrink-0 text-xs text-g-400">
            {{ $t("notice.read") }}
          </span>
          <div v-else class="ml-2 size-2 rounded-full bg-danger shrink-0"></div>
        </li>
      </ul>

      <!-- 空状态 -->
      <div
        v-show="noticeList.length === 0"
        class="h-full text-g-500 text-center bg-transparent! flex flex-col items-center justify-center mt-12"
      >
        <FaSvgIcon icon="system-uicons:inbox" class="text-5xl" />
        <p class="mt-3.5 text-xs bg-transparent!">{{ $t("notice.empty") }}</p>
      </div>
    </ElScrollbar>

    <div class="box-border w-full px-3.5 pt-2 pb-3.5 shrink-0">
      <ElButton class="w-full" @click="handleViewAll" v-ripple>
        {{ $t("notice.viewAll") }}
      </ElButton>
    </div>
  </div>

  <FaDialog
    v-model="detailVisible"
    :title="$t('notice.detail')"
    width="min(920px, calc(100vw - 48px))"
    dialog-class="fa-notice-detail"
    modal-class="fa-notice-detail"
    form-mode="detail"
    confirm-text="关闭"
    @close="detailVisible = false"
  >
    <div v-if="activeNotice" class="notice-detail">
      <div class="notice-detail__head">
        <h3 class="notice-detail__title">{{ activeNotice.title }}</h3>
        <div class="notice-detail__meta">
          <FaStatusTag
            :type="activeNotice.type === 2 ? 'warning' : 'primary'"
            :label="noticeTypeLabel(activeNotice.type)"
          />
          <span class="notice-detail__time">{{ activeNotice.time }}</span>
        </div>
        <p v-if="activeNotice.description.trim()" class="notice-detail__desc">
          {{ activeNotice.description }}
        </p>
      </div>
      <div class="notice-detail__body">
        <FaMarkdownRenderer v-if="activeNotice.content" :content="activeNotice.content" />
        <span v-else class="text-xs text-g-500">{{ $t("notice.emptyContent") }}</span>
      </div>
    </div>
  </FaDialog>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from "vue";
import { useI18n } from "vue-i18n";
import { useRouter } from "vue-router";

import NoticeAPI from "@/api/module_system/notice";
import { useDictStore, useNoticeStore } from "@stores";

defineOptions({ name: "FaNotification" });

const router = useRouter();
const { t } = useI18n();
const dictStore = useDictStore();
const noticeStore = useNoticeStore();

interface NoticeItem {
  id?: number;
  title: string;
  time: string;
  content: string;
  description: string;
  read: boolean;
  type: number;
}

interface Props {
  value: boolean;
}

const props = withDefaults(defineProps<Props>(), {});

interface Emits {
  "update:value": [value: boolean];
}

const emit = defineEmits<Emits>();

const show = ref(false);
const visible = ref(false);
const noticeList = ref<NoticeItem[]>([]);
const loading = ref(false);
const detailVisible = ref(false);
const activeNotice = ref<NoticeItem | null>(null);

const getNoticeIcon = (type: number) =>
  type === 2 ? "ri:megaphone-line" : "ri:notification-3-line";

function noticeTypeLabel(type?: number) {
  const fallback = type === 2 ? t("notice.typeAnnounce") : t("notice.typeNotice");
  const lab = dictStore.getDictLabel("sys_notice_type", String(type ?? 1));
  if (typeof lab === "string") return fallback;
  return lab.dict_label || fallback;
}

const fetchNotices = async () => {
  loading.value = true;
  try {
    const res = await NoticeAPI.listNoticeAvailable();
    const items = res.data?.data ?? [];
    const readSet = new Set(noticeStore.readIds);
    noticeStore.applyAvailable(items);
    noticeList.value = items.map((n) => ({
      id: n.id,
      title: n.notice_title ?? "",
      time: n.created_time ?? "",
      content: n.notice_content ?? "",
      description: n.description ?? "",
      read: n.id != null && readSet.has(n.id),
      type: Number(n.notice_type) || 1,
    }));
  } catch {
    noticeList.value = [];
  } finally {
    loading.value = false;
  }
};

onMounted(() => fetchNotices());
watch(visible, (v) => {
  if (v) fetchNotices();
});

const handleViewAll = () => {
  router.push("/system/notice");
  emit("update:value", false);
};

const handleOpenNotice = (item: NoticeItem) => {
  activeNotice.value = item;
  detailVisible.value = true;
  if (!item.read && item.id != null) {
    item.read = true;
    noticeStore.markAsRead(item.id);
  }
};

const showNotice = (open: boolean) => {
  if (open) {
    visible.value = true;
    setTimeout(() => {
      show.value = true;
    }, 5);
  } else {
    show.value = false;
    setTimeout(() => {
      visible.value = false;
    }, 350);
  }
};

watch(
  () => props.value,
  (newValue) => {
    showNotice(newValue);
  }
);
</script>

<style scoped>
@reference '@styles/tailwind.css';

.fa-notification-panel {
  @apply absolute 
  top-14.5
  right-5 
  w-90 
  h-125
  overflow-hidden 
  transition-all 
  duration-300
  origin-top 
  will-change-[top,left] 
  max-[640px]:top-16.25
  max-[640px]:right-0
  max-[640px]:w-full 
  max-[640px]:h-[80vh];
}

.fa-notification-panel.fa-notification-panel {
  border-radius: calc(var(--custom-radius) + 2px) !important;
}

.scrollbar-thin::-webkit-scrollbar {
  width: 5px !important;
}

.dark .scrollbar-thin::-webkit-scrollbar-track {
  background-color: var(--default-box-color);
}

.dark .scrollbar-thin::-webkit-scrollbar-thumb {
  background-color: var(--fa-scrollbar-thumb-dark) !important;
}

.notice-detail__head {
  padding-bottom: 12px;
  margin-bottom: 12px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.notice-detail__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  line-height: 1.5;
  color: var(--el-text-color-primary);
}

.notice-detail__meta {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-top: 8px;
}

.notice-detail__time,
.notice-detail__desc {
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-secondary);
}

.notice-detail__desc {
  margin: 8px 0 0;
}

.notice-detail__body {
  max-height: min(62vh, 640px);
  overflow: auto;
}

.notice-detail__body :deep(table) {
  width: 100% !important;
  min-width: 100%;
  table-layout: auto !important;
}

.notice-detail__body :deep(col) {
  width: auto !important;
}

.notice-detail__body :deep(th),
.notice-detail__body :deep(td) {
  width: auto !important;
  min-width: 96px;
  white-space: normal;
  word-break: normal;
  overflow-wrap: break-word;
  vertical-align: top;
}

.notice-detail__body :deep(img) {
  max-width: 100%;
}
</style>
