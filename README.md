# Code Map · 代码地图生成技能

![version](https://img.shields.io/badge/version-1.1.0-blue.svg)
![license](https://img.shields.io/badge/license-MIT-green.svg)
![output](https://img.shields.io/badge/output-single%20HTML%20%2B%20offline-orange.svg)
![node](https://img.shields.io/badge/Node-22%2B%20%28build%20only%29-lightgrey.svg)

> **一句话**：把一次迭代、一个需求、一份 PR、一个教学章节，甚至一个陌生仓库，生成一张**可交互、离线可打开的单文件 HTML 代码地图**。让人沿着导览线就能看懂代码怎么跑、这次改了什么。

![代码地图首屏：电子签发起链路新人地图](case/roster-esign-onboarding/overview.png)

*上图是真实产物的渲染截图，不是示意图：以 `ihr360-roster-plugin` 为例，9 站导览带你从启动装配走到外部电子签供应商。*

## 你有没有遇到过这些场景

- 新人入职，对着几百个类不知道从哪开始看，老人反复讲同一遍；
- PR 里改了十几个文件，评审者很难在脑子里把它们串成一条链；
- 技术分享写完文档，代码和讲解对不上，过两个月自己都看不懂；
- 想干脆利落地讲清「这个功能到底怎么跑起来的」，却只能贴一堆文件路径。

**代码地图就是为这些时刻准备的**：一张图同时给出「工程树 / 调用关系 / 设计意图」，并且可以自己走、可以发给别人、可以归档进 Git。

## 它是什么

一张代码地图由三栏构成，任何一栏点击，另外两栏会同步定位高亮，SVG 连线贯穿三栏：

| 区域 | 内容 | 你能得到什么 |
| --- | --- | --- |
| **左栏：工程树** | IDEA 风格目录树，可搜索、可折叠、带状态徽标 | 一眼看清模块边界与关键类在哪 |
| **中栏：三张图** | 全景图 / 时序图 / 流程图，五色语义标记 | 从静态拓扑到运行时调用链，一页看全 |
| **右栏：说明卡** | 每个节点的职责、设计原因、关键代码、坑点 | 不只告诉你「是什么」，还讲「为什么」 |
| **顶部：导览条** | 6–10 站「跟着流程走」 | 按叙事顺序阅读，不迷路 |

五色语义：**绿=核心主干，灰=复用既有，蓝=外部依赖，橙=分支兜底，红=错误出口**。图例本身就是导航。

## 它能帮你做什么：五种场景

| 场景 | 你说一句话 | 产出 |
| --- | --- | --- |
| **S1 教学章节** | 「生成第 2-2 节的全景图」 | 装配 → 核心抽象 → 主链路 → 收尾的导览手册 |
| **S2 迭代对比** | 「v1.2 → v1.3 改了什么」 | 基于 git 基线的变更复盘：改了什么 / 为什么 / 影响面 |
| **S3 需求蓝图** | 「这个需求怎么做，给我开发导览」 | 目标态施工图，导览顺序即开发顺序（明确标注为建议实现） |
| **S4 PR 讲解** | 「讲讲这个 PR」 | 评审图：意图 / 实现 / 关注点三问，只画 PR 触及的子图 |
| **S5 架构 Onboarding** | 「画一张新人 onboarding 架构图」 | 陌生仓库地图：模块职责 + 一次请求的生命周期 |

## 怎么用：三条路径，按需选一条

### 路径 1：零安装，先看成品

```bash
git clone https://github.com/Gaoxiansheng/code-spec-map.git
cd code-spec-map
```

用浏览器直接打开 `case/roster-esign-onboarding/code-map.html`（Windows 双击即可）。无需 Node、无需服务端、无需联网。

### 路径 2：装成 WorkBuddy 技能，对话生成（推荐）

```bash
cp -r code-spec-map ~/.workbuddy/skills/
```

然后在 WorkBuddy 对话里直接说上面表格里的任意一句话。技能会自动完成「识别场景 → 收集素材 → 构建数据 → 两层校验 → 交付 HTML」。适合你不想手工整理 JSON 的情况。

### 路径 3：纯命令行，从 JSON 契约生成

```bash
# 1. 以示例数据为模板，填好你的 MAP_META / TREE / DOCS / TOUR / 三张图源
cp assets/example-map.json my-map.json

# 2. 一键生成 HTML（自动做契约校验、页签裁剪、vendor 拷贝、静态校验）
node scripts/build-map.mjs --data my-map.json --out ./my-map

# 3. 静态校验（0 错误才可交付）
node scripts/validate-map.js ./my-map/<slug>.html

# 4. 有 Node 22+ 与 Chrome/Edge 时，跑真渲染验收并导出 SVG/PNG
node scripts/render-map.mjs --html ./my-map/<slug>.html
```

生成物默认写在 `<你的项目>/docs/code-map/<slug>/`；重复生成需加 `--force`。数据契约详见 [`references/data-spec.md`](references/data-spec.md)，场景配置详见 [`references/scenarios.md`](references/scenarios.md)。真实项目的完整数据源见 [`case/roster-esign-onboarding/map-data.json`](case/roster-esign-onboarding/map-data.json) 与 [`build_data.py`](case/roster-esign-onboarding/build_data.py)。

## 好处：为什么值得用

- **对新人**：不用追着人问「这个类是干嘛的」，按导览 1→N 走一遍就能建立全局认知。
- **对评审者**：PR 的意图、实现、关注点被压进一张图，讨论有共同参照物。
- **对分享者**：教程/分享图文同源，代码改了改 JSON 重新生成即可，不会文档与实现脱节。
- **对维护者**：地图可版本化、可 diff；迭代时保留原编号与 doc id，不会出现多个互相矛盾的「最新版」。
- **对所有人**：产物是**一个 HTML 文件**，邮件、IM、U 盘、内网隔离环境都能传，不依赖任何在线服务。

## 技术亮点

### 1. 单文件离线自包含

Mermaid 以 `assets/vendor/mermaid.min.js` 本地打包，不访问 CDN、不需要构建、不需要服务端。生成的 HTML 双击就能看，断网、内网、air-gapped 环境同样可用。渲染验收脚本会强制检查**零外部请求**。

### 2. 生成 = 换数据，不改引擎

`assets/code-map-template.html` 是渲染引擎 + 示例数据。生成时只整体替换 `MAP-DATA-START` 到 `MAP-DATA-END` 之间的 **7 个数据结构**：`MAP_META`、`OVER_SRC / SEQ_SRC / FLOW_SRC`、`TREE`、`DOCS`、`TOUR`。模板引擎一行不动，升级数据不会破坏交互。

### 3. JSON 契约 + 一键构建

同一份数据可派生 HTML / SVG / PNG。`build-map.mjs` 负责契约校验、替换数据区、按 `tabs` 字段裁剪页签、确保 vendor 就位，并自动调用静态校验器；产物已存在时拒绝覆盖，避免误删人工修改。

### 4. 联动关键词静态校验，杜绝「点了没反应」

树节点通过 `kw` 锚定图内节点。校验器逐一验证每个 `kw` 都是某张图源码的子串；同时拦截时序图 `alt/loop` 不配对、未声明参与者、`flowchart` 的 subgraph 未闭合等 Mermaid 语法红线——避免「静态校验 0 错误但浏览器渲染白屏」。

### 5. 两层质量门禁，真浏览器验收

`render-map.mjs` 用 **Node 22 内置 WebSocket + Chrome DevTools Protocol** 直接驱动浏览器，零 Playwright 依赖。它真渲染三张图，并逐项检查页签切换、三方联动出线、说明卡筛选、树搜索、导览翻站、滚动跟随连线重绘、无运行时异常；通过后导出 SVG、全景 PNG、联动预览 PNG 和验证报告 JSON。

### 6. 场景可配置，不是一次性模板

五种场景各有自己的页签组合、badge 语义、说明卡口径和 TOUR 动线，由 `references/scenarios.md` 固化。同一套引擎能表达教学、迭代、蓝图、评审、Onboarding 五种完全不同的叙事。

### 7. 事实纪律写进工作流

技能要求画图前重建事实基线（分支 / HEAD / 日期），严格区分「已核对的当前行为 / 评审后的建议行为 / 已实施且验证的行为」。蓝图场景必须标注目标态，不能把建议写成已生效——这在 AI 生成文档里尤其重要。

## 生成管线

```mermaid
flowchart LR
    A[迭代 / 需求 / PR / 章节 / 陌生仓库] --> B[素材采集<br/>extract-diff.sh 或源码精读]
    B --> C[JSON 数据契约<br/>MAP_META TREE DOCS TOUR 三图源]
    C --> D[build-map.mjs<br/>契约校验 + 模板注入]
    D --> E[validate-map.js<br/>0 错误才继续]
    E --> F[render-map.mjs<br/>CDP 真渲染 + SVG/PNG]
    F --> G[单文件 HTML<br/>离线可打开]
```

## 两个真实案例

**① S1 教学章节** —— [`case/demo-2-1-code-map.html`](case/demo-2-1-code-map.html)：把一个教学章节串成装配 → 核心抽象 → 主链路 → 收尾，重点类逐张说明卡。

**② S5 架构 Onboarding** —— [`case/roster-esign-onboarding/code-map.html`](case/roster-esign-onboarding/code-map.html)：以真实 Maven 多模块项目 `ihr360-roster-plugin` 为例，11 个顶层模块、约 2460 个 Java 文件，9 站导览从启动装配一路走到外部电子签供应商。基线写进副标题：`develop@64443202a`，已核对当前源码，**不是改后蓝图**。

主链路：
`EsignProcess2ndController` → `EsignProcessManager` → `EsignApplyManager.handleBatchSend` → `EsignEventServiceImpl` → `EsignSendConsumer` / `EsignSendServiceImpl` → `InitiateSignParamFacade` → `SignApiClient.batchSignContract`

### 案例实拍与导出图

**全景图页签** —— 颜色按新人视角分层：绿=container 入口层，灰=project 领域层，橙=daemon 异步层，蓝=外部电子签供应商：

![全景图页签](case/roster-esign-onboarding/overview.png)

**三方联动** —— 点击启动类后，左树节点、右栏说明卡同步高亮，虚线 SVG 连线贯穿三栏：

![联动预览](case/roster-esign-onboarding/linkage.png)

**三张页签的独立 SVG 导出**（由真渲染验收生成，可单独用于文档）：
[全景图](case/roster-esign-onboarding/over.svg) · [时序图](case/roster-esign-onboarding/seq.svg) · [流程图](case/roster-esign-onboarding/flow.svg)

**验收报告**：[`render-report.json`](case/roster-esign-onboarding/render-report.json) —— 11 项真渲染检查全绿，无外部请求、无运行时异常。

## 目录结构

```
code-spec-map/
├── SKILL.md                       # 技能入口：事实纪律 + 五步工作流
├── assets/
│   ├── code-map-template.html     # 渲染引擎 + 示例数据（MAP-DATA 区间）
│   ├── example-map.json           # JSON 数据契约完整示例
│   └── vendor/mermaid.min.js      # 离线 Mermaid
├── references/
│   ├── data-spec.md               # 数据契约、kw 联动规则、Mermaid 语法红线
│   └── scenarios.md               # 五种场景的素材来源、徽标语义、导览动线
├── scripts/
│   ├── extract-diff.sh            # 采集 git 基线变更（S2/S4）
│   ├── build-map.mjs              # JSON 契约 → HTML（自动校验，--force 覆盖）
│   ├── render-map.mjs             # CDP 真渲染验收 + SVG/PNG 导出
│   └── validate-map.js            # 静态一致性校验
└── case/
    ├── demo-2-1-code-map.html     #   教学场景（S1）
    ├── vendor/mermaid.min.js
    └── roster-esign-onboarding/   #   真实项目 Onboarding 案例（S5）
        ├── code-map.html          #     可交互单文件成品
        ├── overview.png           #     全景图实拍
        ├── linkage.png            #     三方联动实拍
        ├── over.svg / seq.svg / flow.svg   # 三张页签导出图
        ├── map-data.json          #     完整数据源（可迭代）
        ├── build_data.py          #     数据生成脚本
        └── render-report.json     #     真渲染验收报告
```

## 环境要求

- **看地图**：任意现代浏览器即可，不需要 Node、不需要联网。
- **生成地图**：Node.js 22+（构建脚本与渲染脚本）。
- **真渲染验收**：Chrome 或 Edge；找不到 Chrome 时可用 `--chrome <浏览器路径>` 指定。
- 未跑真渲染时请如实说明仅通过静态校验，不要声称 SVG/PNG 已生成。

## License

MIT

---

如果这张地图帮你讲清过一次代码，欢迎 Star。也欢迎在 Issue 里聊聊你想用地图讲的下一个主题。
