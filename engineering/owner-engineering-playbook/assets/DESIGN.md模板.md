# DESIGN.md

> **项目视觉设计系统** - AI 编程助手自动读取此文件以确保 UI 视觉一致性

---

## 项目信息

- **项目名称**: [填写项目名称]
- **设计更新**: [YYYY-MM-DD]
- **参考设计**: [可选，如 "参考 Claude 的温暖编辑式风格"]

---

## 颜色系统

### 主色调

```css
--primary: #3B82F6;        /* 主色 - 按钮、链接、重点 */
--primary-hover: #2563EB;  /* 主色悬停 */
--primary-light: #DBEAFE; /* 主色浅色背景 */

--secondary: #F3F4F6;      /* 次要背景色 */
--accent: #8B5CF6;         /* 强调色 */
```

**使用场景：**
- Primary: 主要操作按钮、链接、选中状态
- Secondary: 卡片背景、次要区域
- Accent: 重要提示、徽章、高亮

### 语义色

```css
--success: #10B981;  /* 成功 - 绿色 */
--warning: #F59E0B;  /* 警告 - 黄色 */
--error: #EF4444;    /* 错误 - 红色 */
--info: #3B82F6;     /* 信息 - 蓝色 */
```

### 文本色

```css
--text-primary: #111827;    /* 主要文本 - 标题、正文 */
--text-secondary: #6B7280;  /* 次要文本 - 说明、辅助信息 */
--text-tertiary: #9CA3AF;   /* 三级文本 - 禁用、占位符 */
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
- 文本: white
- Hover: var(--primary-hover)
- 圆角: 8px
- Padding: 12px 24px
- 字重: 500

**次要按钮 (Secondary)**
- 背景: transparent
- 边框: 1px solid var(--border-medium)
- 文本: var(--text-primary)
- Hover: var(--bg-secondary)

**危险按钮 (Danger)**
- 背景: var(--error)
- 文本: white
- Hover: 更深的红色
```

### 输入框

```markdown
- 边框: 1px solid var(--border-light)
- Focus 边框: 2px solid var(--primary)
- 圆角: 8px
- Padding: 12px 16px
- 字号: 16px (防止移动端自动缩放)
- Placeholder: var(--text-tertiary)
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
- 必填字段标记: 红色星号 *
- 错误提示: var(--error) 颜色，12px 字号
- 成功提示: var(--success) 颜色
- 间距: Label 与输入框 8px，输入框之间 16px
```

---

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

## 响应式断点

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

- **正文文本**: 至少 4.5:1（WCAG AA）
- **大号文本** (18px+): 至少 3:1
- **交互元素**: 至少 3:1

### 焦点状态

```css
--focus-ring: 0 0 0 3px rgba(59, 130, 246, 0.3); /* 蓝色外发光 */
```

所有可交互元素（按钮、链接、输入框）必须有清晰的焦点状态。

### 语义化

- 使用语义化 HTML 标签（`<button>`, `<nav>`, `<main>`）
- 图片必须有 `alt` 属性
- 表单 `label` 必须关联 `input`

---

## 使用指南

### 在开发时

**方式 A：告诉 AI 助手**
```
请使用项目根目录的 DESIGN.md 创建一个登录表单
```

**方式 B：Tailwind CSS 配置**
在 `tailwind.config.js` 中引用 DESIGN.md 的颜色和间距：

```js
module.exports = {
  theme: {
    extend: {
      colors: {
        primary: '#3B82F6',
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

- [ ] 所有颜色都来自 DESIGN.md（无硬编码颜色值）
- [ ] 字体、字号遵循 DESIGN.md 规则
- [ ] 间距使用标准值（4px 的倍数）
- [ ] 圆角和阴影符合规范
- [ ] 交互元素有焦点状态
- [ ] 对比度达标（使用工具检查）

---

## 更新记录

| 日期 | 变更内容 | 决策依据 |
|------|---------|---------|
| YYYY-MM-DD | 创建初始版本 | 项目启动 |
| | | |
| | | |

---

## 参考资源

- [awesome-design-md](https://github.com/VoltAgent/awesome-design-md) - 134 个知名产品的设计系统分析
- [Tailwind CSS 文档](https://tailwindcss.com/docs) - 实用 CSS 框架
- [WCAG 2.1](https://www.w3.org/WAI/WCAG21/quickref/) - 可访问性标准
