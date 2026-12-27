# DESIGN.md

> **项目视觉设计系统**　下方为浅色主题示例。优先沿用已有设计值。任务中明确引用相关段落，用实现和实际渲染核对生效情况。

---

## 项目信息

- **项目名称**: [填写项目名称]
- **设计更新**: [YYYY-MM-DD]
- **使用者与首屏任务**　[谁要完成什么，第一眼需看见什么]
- **参考依据**　[组件名、主题文件、设计稿或公开页面，注明视口和状态。截图推测单独列出]
- **保持不变**　[品牌特征、实现约束、键盘顺序]
- **本轮改动**　[改变哪个变量，怎样判定完成]
- **取值来源**　[设计值由哪一处维护，怎样映射到组件或生成配置]

---

## 颜色系统

### 主色调

```css
--primary: #1D4ED8;        /* 主色 - 按钮、链接、重点 */
--primary-hover: #1E40AF;  /* 主色悬停 */
--primary-light: #DBEAFE; /* 主色浅色背景 */

--secondary: #F3F4F6;      /* 次要背景色 */
--accent: #6D28D9;         /* 强调色 */
```

**使用场景：**
- Primary: 主要操作按钮、链接、选中状态
- Secondary: 卡片背景、次要区域
- Accent: 重要提示、徽章、高亮

### 语义色

```css
--success: #0F766E;  /* 成功 - 绿色 */
--warning: #92400E;  /* 警告 - 黄色 */
--error-hover: #991B1B;
--error: #B91C1C;    /* 错误 - 红色 */
--info: #1D4ED8;     /* 信息 - 蓝色 */
```

### 文本色

```css
--text-primary: #111827;    /* 主要文本 - 标题、正文 */
--text-secondary: #475569;  /* 次要文本 - 说明、辅助信息 */
--text-tertiary: #9CA3AF;   /* 禁用态示例，勿用于有效提示 */
--text-inverse: #FFFFFF;    /* 反色文本 - 深色背景上的文字 */
```

### 背景色

```css
--bg-primary: #FFFFFF;      /* 主背景 */
--bg-secondary: #F9FAFB;    /* 次要背景 - 页面底色 */
--bg-tertiary: #F3F4F6;     /* 三级背景 - 卡片、模块 */
--bg-dark: #111827;         /* 深色背景 */
```

### 边框色

```css
--border-light: #E5E7EB;    /* 浅色边框 */
--border-medium: #D1D5DB;   /* 中等边框 */
--border-control: #64748B; /* 区分输入框所必需的边界 */
--border-dark: #9CA3AF;     /* 深色边框 */
```

---

## 字体系统

### 字体族

```css
--font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
--font-serif: 'Georgia', 'Times New Roman', serif;
--font-mono: 'Fira Code', 'Monaco', 'Consolas', monospace;
```

**使用场景：**
- Sans: 默认字体，用于标题和正文
- Serif: 编辑式、文学性内容（可选）
- Mono: 代码、终端输出

### 字号与行高

| 用途 | 类名/变量 | 字号 | 行高 | 字重 |
|------|----------|------|------|------|
| **超大标题** | `text-4xl` | 36px | 44px | 700 |
| **大标题** | `text-3xl` | 30px | 38px | 700 |
| **标题** | `text-2xl` | 24px | 32px | 600 |
| **小标题** | `text-xl` | 20px | 28px | 600 |
| **正文大** | `text-lg` | 18px | 28px | 400 |
| **正文** | `text-base` | 16px | 24px | 400 |
| **正文小** | `text-sm` | 14px | 20px | 400 |
| **辅助文本** | `text-xs` | 12px | 16px | 400 |
| **代码** | `text-code` | 14px | 20px | 400 |

### 字重

```css
--font-normal: 400;   /* 正文 */
--font-medium: 500;   /* 加重正文 */
--font-semibold: 600; /* 小标题 */
--font-bold: 700;     /* 大标题 */
```

---

## 间距系统

### 基准单位：4px

```css
--spacing-xs: 4px;    /* 0.25rem */
--spacing-sm: 8px;    /* 0.5rem */
--spacing-md: 16px;   /* 1rem */
--spacing-lg: 24px;   /* 1.5rem */
--spacing-xl: 32px;   /* 2rem */
--spacing-2xl: 48px;  /* 3rem */
--spacing-3xl: 64px;  /* 4rem */
```

### 组件内边距

| 组件 | Padding |
|------|---------|
| **按钮** - 小 | 8px 16px |
| **按钮** - 中 | 12px 24px |
| **按钮** - 大 | 16px 32px |
| **输入框** | 12px 16px |
| **卡片** | 24px |
| **模态框** | 32px |
| **页面容器** | 32px 或 5% |

### 组件间距

- **相关元素**: 8px
- **同类组件**: 16px
- **不同模块**: 24px
- **页面分区**: 48px

---

## 圆角

```css
--radius-sm: 4px;    /* 小元素 - 徽章、标签 */
--radius-md: 8px;    /* 中等 - 按钮、输入框、卡片 */
--radius-lg: 12px;   /* 大元素 - 模态框、大卡片 */
--radius-xl: 16px;   /* 超大 - 特殊容器 */
--radius-full: 9999px; /* 圆形 - 头像、圆形按钮 */
```

---

## 阴影

```css
/* 轻微提升 - 悬停状态 */
--shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);

/* 普通卡片 */
--shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1),
             0 2px 4px -1px rgba(0, 0, 0, 0.06);

/* 强调元素 - 模态框 */
--shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1),
             0 4px 6px -2px rgba(0, 0, 0, 0.05);

/* 深度阴影 - 下拉菜单 */
--shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1),
             0 10px 10px -5px rgba(0, 0, 0, 0.04);
```

---

## 组件规范

### 按钮

```markdown
**主要按钮 (Primary)**
- 背景: var(--primary)
- 文本: var(--text-inverse)
- Hover: var(--primary-hover)
- 圆角: 8px
- Padding: 12px 24px
- 字重: 500

**次要按钮 (Secondary)**
- 背景: transparent
- 边框使用 1px solid var(--border-control)
- 文本: var(--text-primary)
- Hover: var(--bg-secondary)

**危险按钮 (Danger)**
- 背景: var(--error)
- 文本: var(--text-inverse)
- Hover 使用 var(--error-hover)
```

### 输入框

```markdown
- 边框使用 1px solid var(--border-control)
- 聚焦时使用外轮廓，保留输入框原有尺寸
- 圆角: 8px
- Padding: 12px 16px
- 字号: 16px (结合用户缩放与字体设置检查)
- Placeholder 使用 var(--text-secondary)，另保留可见标签
```

### 卡片

```markdown
- 背景: white
- 边框: 1px solid var(--border-light) (可选)
- 阴影: var(--shadow-md)
- 圆角: 12px
- Padding: 24px
```

### 表单

```markdown
- Label 在输入框上方，字重 500
- 必填字段有可见的“必填”说明与对应的程序化标记
- 错误提示: var(--error) 颜色，12px 字号
- 成功提示: var(--success) 颜色
- 间距: Label 与输入框 8px，输入框之间 16px
```

---

### 状态与文案

| 用户看到什么 | 触发条件 | 下一步 |
|---|---|---|
| 搜索中 | 请求已发出，结果尚未到达 | 显示真实状态，保留输入 |
| 找不到匹配项 | 查询成功且记录数为零 | 清除筛选或换词 |
| 加载失败 | 服务返回错误或超时 | 保留原条件，允许重试 |
| 无访问权限 | 已确认无此权限 | 说明可行的返回路径 |
| 结果列表 | 有权访问且请求成功 | 保留标题、关键字段和主要操作 |

## 动画与过渡

```css
--transition-fast: 150ms ease-in-out;    /* 按钮、链接 */
--transition-base: 250ms ease-in-out;    /* 卡片、下拉 */
--transition-slow: 350ms ease-in-out;    /* 模态框、侧边栏 */
```

**使用场景：**
- Hover 状态: `transition-fast`
- 下拉菜单: `transition-base`
- 模态框淡入淡出: `transition-slow`

---

若系统请求减少动态效果，移除大幅缩放、位移和视差，保留文字反馈。无动画时应能完成同一个操作。透明层需有实色回退。

## 响应式断点

下面是示例。根据内容何时拥挤、截断或遮挡决定实际断点。单个组件也要放进窄容器试一次。

```css
--breakpoint-sm: 640px;   /* 手机 */
--breakpoint-md: 768px;   /* 平板 */
--breakpoint-lg: 1024px;  /* 笔记本 */
--breakpoint-xl: 1280px;  /* 桌面 */
--breakpoint-2xl: 1536px; /* 大屏 */
```

---

## 可访问性

### 对比度要求

- 普通文字和按钮标签按至少 4.5∶1 检查。大字号通常指至少 18pt（24 CSS px）或至少 14pt 粗体（约 18.67 CSS px），对应最低 3∶1。中文等文字按等效字号核对。18px 常规字仍用 4.5∶1。详见 [文字对比度](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)。
- 识别控件或状态所必需的视觉线索与相邻颜色至少 3∶1。装饰边、禁用态和文字分别按适用条款判断。参见 [非文字对比度](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)。
- 本例白字与 #1D4ED8 约 6.70∶1。核对悬停、聚焦、选中和叠加背景下实际呈现的色对。不要把 4.49 四舍五入判成 4.5。
- 指针目标按 [目标尺寸与例外](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html) 核对。24 × 24 CSS px 有间距等例外。约 48 × 48 是方便触控的设计建议。

### 焦点状态

```css
--focus-ring: 0 0 0 2px var(--bg-primary), 0 0 0 5px var(--primary); /* 浅底示例 */
```

用 :focus-visible 保留清楚的焦点提示，不要只依靠阴影。强制颜色模式使用可见轮廓。固定页头和底栏不能完全挡住焦点。

### 语义化

- 使用语义化 HTML 标签（`<button>`, `<nav>`, `<main>`）
- 图片必须有 `alt` 属性
- 表单 `label` 必须关联 `input`

---

## 使用指南

### 在开发时

**方式 A：告诉 AI 助手**
```
先读现有表单和 DESIGN.md。沿用主按钮与输入框样式，只调整错误恢复。
验证长错误文案、键盘焦点、窄屏与减少动态效果。给出改动前后的证据。
```

**方式 B：Tailwind CSS 配置**
在 `tailwind.config.js` 中引用 DESIGN.md 的颜色和间距：

```js
module.exports = {
  theme: {
    extend: {
      colors: {
        primary: '#1D4ED8',
        secondary: '#F3F4F6',
        // ... 从 DESIGN.md 复制
      },
      spacing: {
        // 使用 DESIGN.md 的间距系统
      }
    }
  }
}
```

**方式 C：CSS 变量**
创建 `styles/design-tokens.css`：

```css
:root {
  /* 从 DESIGN.md 复制所有 CSS 变量 */
}
```

### 验收清单

在提交代码前检查：

- [ ] 核对项目实际使用的颜色来源与 DESIGN.md 中的角色映射，避免无依据的局部色值
- [ ] 字体、字号遵循 DESIGN.md 规则
- [ ] 间距遵循项目约定，本示例以 4px 为基准
- [ ] 圆角和阴影符合规范
- [ ] 键盘可完成主流程。焦点清楚且不会被固定栏完全挡住。试过弹窗打开、关闭和返回
- [ ] 对比度达标，列出关键色对和未测的动态背景
- [ ] 纵向布局在等效 320 CSS px 下可重排。需要二维浏览的例外区域单独记录。验证真实长文案、失败状态和减少动态效果

---

## 更新记录

| 日期 | 变更内容 | 决策依据 |
|------|---------|---------|
| YYYY-MM-DD | 创建初始版本 | 项目启动 |
| | | |
| | | |

---

## 参考资源

- [awesome-design-md 案例索引](https://github.com/VoltAgent/awesome-design-md)
- [Tailwind CSS 文档](https://tailwindcss.com/docs) - 实用 CSS 框架
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
- [DESIGN.md 格式规范](https://github.com/google-labs-code/design.md/blob/main/docs/spec.md)，需要结构化交换时核对格式与下游读取要求
