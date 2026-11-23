import { defineConfig } from 'vitepress'

/** 指南侧边栏(src/guide/ 下实际存在的文档) */
const zhGuideSidebar = [
  {
    text: '快速开始',
    items: [
      { text: '项目概述', link: '/guide/overview' },
      { text: '为什么选择 OrientaisapiAdmin？', link: '/guide/why' },
      { text: '快速开始', link: '/guide/start' },
    ],
  },
  {
    text: '开发指南',
    items: [
      { text: '前端开发指南', link: '/guide/frontend' },
      { text: '后端开发指南', link: '/guide/backend' },
      { text: '开发规范', link: '/guide/guidelines' },
    ],
  },
  {
    text: '部署与发布',
    items: [
      { text: '部署指南', link: '/guide/deployment' },
      { text: '更新日志', link: '/guide/changelog' },
    ],
  },
]

// https://vitepress.dev/reference/site-config
export default defineConfig({
  base: '/',
  title: 'OrientaisapiAdmin',
  description: '基于 Orientaisapi + Vue3 + TypeScript 构建的企业级中后台解决方案,AI 驱动的全栈开发平台。',
  srcDir: 'src',
  outDir: 'dist',
  lang: 'zh-CN',
  lastUpdated: true,
  cleanUrls: true,
  metaChunk: true,
  themeConfig: {
    logo: '/logo.svg',
    search: {
      provider: 'local',
      options: {
        translations: {
          button: { buttonText: '搜索文档', buttonAriaLabel: '搜索文档' },
          modal: {
            footer: {
              selectText: '选择',
              navigateText: '切换',
              closeText: '关闭',
            },
          },
        },
      },
    },
    nav: [
      { text: '首页', link: '/' },
      {
        text: '快速开始',
        items: [
          { text: '项目概述', link: '/guide/overview' },
          { text: '为什么选择 OrientaisapiAdmin？', link: '/guide/why' },
          { text: '快速开始', link: '/guide/start' },
        ],
      },
      {
        text: '开发指南',
        items: [
          { text: '前端开发指南', link: '/guide/frontend' },
          { text: '后端开发指南', link: '/guide/backend' },
          { text: '开发规范', link: '/guide/guidelines' },
        ],
      },
      {
        text: '部署与发布',
        items: [
          { text: '部署指南', link: '/guide/deployment' },
          { text: '更新日志', link: '/guide/changelog' },
        ],
      },
      { text: '更新日志', link: '/guide/changelog', activeMatch: '^/guide/changelog' },
      { text: '关于', link: '/about/about', activeMatch: '^/about/' },
    ],
    sidebar: {
      '/guide/': zhGuideSidebar,
    },
    socialLinks: [
      { icon: 'github', link: 'https://github.com/OrientaisapiAdmin/OrientaisapiAdmin' },
      { icon: 'gitee', link: 'https://gitee.com/OrientaisapiAdmin/OrientaisapiAdmin'},
    ],
    outline: {
      level: [2, 3],
      label: '页面导航',
    },
    lastUpdated: {
      text: '最后更新于',
      formatOptions: {
        dateStyle: 'short',
        timeStyle: 'short',
      },
    },
    returnToTopLabel: '回到顶部',
    sidebarMenuLabel: '菜单',
    darkModeSwitchLabel: '主题',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
  },
})
