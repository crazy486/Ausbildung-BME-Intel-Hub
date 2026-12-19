# Ausbildung-BME-Hub 2.0 架构设计规格说明书（Design Spec）

- **日期**：2026-12-19
- **版本**：v2.0.0
- **状态**：已对齐（方案 A 双轨制元文件入库 + 路线 1 分片静态数据引擎与编辑出版风 React 工作台）

---

## 1. 设计背景与核心目标

面向国内**生物医学工程（BME）本科在读生（18 个月毕业倒计时、启动总预算锁死 3–4 万人民币、纯 DIY 零中介申请德国企业/公立医院双元制 Ausbildung）**，彻底解决 v1.0 站点存在的四大核心痛点：
1. **视觉平庸拥挤、字号过小与孤字折行**：告别 11px–12px 灰框后台模板感、胶囊溢出与孤字断行，全面升级为 **15.5px–16.5px 正文基准、1440px 宽屏留白、现代编辑出版风（Editorial Research Workbench）**。
2. **缺少站内一手官方元文件阅读与改动对比**：从“外链书签墙”升级为**站内原生双语结构化阅读 + 存档原件预览/下载 + 段落/数值级红绿 Inline Diff 高亮（Document Hub）**。
3. **岗位雷达混杂假数据、抓取残缺、双语截断与薪资评分失真**：100% 剔除 `sample` 假数据，打通德国联邦就业局（BA）`pc/v6/jobs` 全分页与 `pc/v4/jobdetails/{base64(refnr)}` 详情全文接口，实现**全德对口岗位全量覆盖、全字段德中双语无截断、原文实标薪资 vs 集体协议参考薪资严格分离、多维去通胀梯度评分**。
4. **政策监控缺乏历史可追溯档案与反爬脏数据熔断**：清除 v1.0 中被 Radware 反爬验证页及 HTML 实体编码差异污染的伪变动记录，建立 **`public/archive/policies/<source_id>/<date>.json` 多版本历史档案馆（Policy Archive）**，支持按「信息源 × 历史日期」查阅完整快照及**任意两版实时跨版本 Diff 对比**。

---

## 2. 目标、非目标与红线原则

### 2.1 核心目标（Goals）
- **0 服务器成本闭环**：100% 静态托管于 GitHub Pages（完美兼容子路径 `./` 与 `/Ausbildung-BME-Intel-Hub/`），由 GitHub Actions 定时运行 Python 采集与清洗流水线。
- **双轨制权威元文件库（方案 A）**：直连公开源自动拉取更新与生成 Diff；受门户防火墙（WAF/Radware）保护的核心官方源内置权威归档基线并配套 `scripts/ingest_doc.py` 本地一键入库，线上巡检遇到 WAF 自动熔断保护已有快照，绝不写入脏数据或误报。
- **全德 BME 真实岗位池**：覆盖三大锁定赛道——① 公立/大学医院医疗技术岗（`MTR`、`MTL`、`OTA/ATA`）、② 医械工业制造岗（`Mechatroniker`、`Elektroniker für Geräte und Systeme`、`Feinwerkmechaniker`、`Industriemechaniker`，严格校验医械/光学/实验室相关性）、③ 大学医院临床护理保底岗（`Pflegefachmann/-frau`）。
- **无 Key 优雅降级**：有 `GEMINI_API_KEY` 时通过官方 `google-genai` SDK（默认 `gemini-2.5-flash`）做增量翻译与提炼；无 Key 或触发限流时，基于完整德语招工全文的深度领域解析器依然产出高质量双语职责、学历/语言门槛、宿舍/交通福利提取、实标薪资识别与多维梯度评分，绝不崩溃或回退到假数据。

### 2.2 非目标与反目标（Non-Goals & Anti-Goals）
- **绝不引入任何假数据或硬编码占位岗位**（`sample_count = 0`）。
- **绝不强行绕过任何官方门户的 CAPTCHA 或反爬挑战页**（遇到反爬页立即标记 `waf_protected` 并保留上一版有效权威快照）。
- **绝不在卡片上堆砌无区分度的重复标签**（每张卡片最多 2–3 个高信息量徽标，列表与详情渐进式披露）。
- **绝不把行业估算薪资冒充为岗位实标薪资**（UI 与数据结构强制区分 `stated` 原文实标 vs `tariff_reference` 集体协议参考 vs `unverified` 未明示需核实）。

---

## 3. 仓库数据层与目录架构规范

```text
public/
├── docs/
│   ├── index.json                      # 官方文件库总目录与更新摘要索引
│   ├── files/                          # 归档官方原始文件（标准存档 PDF 与原文快照 .txt）
│   │   ├── diplo-china-16a-merkblatt.pdf
│   │   ├── auslandsportal-16a-checklist.pdf
│   │   ├── tvaoed-tval-azubi-2026.pdf
│   │   ├── bibb-mtbg-bbig-ausbildungsordnung.pdf
│   │   ├── make-it-in-germany-16a-leitfaden.pdf
│   │   ├── anabin-schulabschluss-anerkennung.pdf
│   │   ├── stag-10-einbuergerung-2025.pdf
│   │   └── aufenthg-18a-familiennachzug.pdf
│   └── parsed/                         # 结构化双语文档 + 章节锚点 + 关键数值卡 + Inline Diff 块
│       ├── diplo-china-16a.json
│       ├── auslandsportal-guide.json
│       ├── tvaoed-tval-tarif.json
│       ├── bibb-ausbildung-ordnungen.json
│       ├── make-it-in-germany-16a.json
│       ├── anabin-anerkennung-guide.json
│       ├── stag-10-einbuergerung.json
│       └── aufenthg-18a-familiennachzug.json
├── archive/
│   └── policies/
│       ├── index.json                  # 所有监控源清单、版本日期列表与结构化变更事件流
│       └── <source_id>/
│           ├── 2025-10-30.json         # 按日期命名的历史完整快照与元数据
│           ├── 2026-05-01.json
│           └── 2026-12-19.json
├── data/
│   ├── jobs.json                       # 全量真实岗位轻量列表索引（同时向下兼容外部 Agent 读取）
│   ├── jobs_details/                   # 按分桶存放的岗位完整双语职责、福利提取与原始德语全文
│   │   └── shard_<00..0f>.json
│   ├── policy_updates.json             # 最新政策监控状态摘要（供总览与外部 Agent 快速消费）
│   └── resources.json                  # 六大官方源门户目录（增加与站内 Document Hub 的双向关联 doc_id）
├── exports/
│   └── latest_briefing.md              # 自动生成的结构化留德双元制周报（供 Gemini / NotebookLM 消费）
└── llms.txt                            # 全站元文件、历史档案与真实岗位库的 AI Agent 索引清单
```

> **分片加载优势**：`public/data/jobs.json` 保存全德所有真实有效/近期下架岗位的核心决策字段（约 300–600 条，体积控制在 ~350 KB 以内，首屏秒开）；完整的数千字德语招工启事原文与分点双语详情按 `refnr` 哈希分入 16 个 `shard_xx.json`（单分片仅 ~40–80 KB），用户点击任意岗位打开右侧详情抽屉时毫秒级按需加载并内存缓存。

---

## 4. 核心功能模块详细规格

### 4.1 模块一：一手元文件整合与变动高亮系统（Document Hub）
- **收录 8 份核心官方一手文档**（覆盖近期签证/薪资/认证 + 中长期永居入籍/配偶团聚/新西兰跳板规划）：
  1. **德国驻华使领馆《§16a 职业培训签证申请须知》与居留法 §16a 条款**（含 1,048 € 税前 / 822 € 净额免自保金标准、B1/B2 语言证明要求、递签材料勾选清单）
  2. **德国外交部 Auslandsportal (`digital.diplo.de`) 线上电子递签规范**（线上预审上传清单、Vorabzustimmung 联邦就业局预批衔接、录指纹流程）
  3. **TVAöD (Bund/VKA) & TVA-L 公立医院学徒集体薪资表（2026 最新执行版）**（精确列出 `2025-04` 至 `2026-05` 调薪前后 1–4 学年税前月薪、单身 I 类税卡预估税后净额及年终奖条款）
  4. **BIBB 联邦职教所津贴统计与五大核心职业法定培训大纲摘要**（`MTBG` 医疗技术法下的 MTR/MTL、`ATA-OTA-G` 下的 OTA/ATA、`BBiG` 下的医械 Mechatroniker / Elektroniker EGS 三年培养模块与全国东西德津贴基准）
  5. **Make it in Germany 职业培训签证与德国雇主 HR 科普指南**（每周 20 小时兼职合法权限、非欧盟直招流程说明，可直接附入网申邮件打消 HR 顾虑）
  6. **Anabin & Anerkennung 学历评估与各州中学毕业证等效认证操作指引**（针对 MTR/MTL/OTA 医院学校强制要求的 `Zeugnisanerkennungsstelle` 州级认证周期与公证海牙认证 Apostille 预算分配）
  7. **【中长期跟踪】德国《国籍法》(StAG §10) 5 年入籍与 §18c 本土毕业生 2 年永居核心条款**（明确标注 2025 年 10 月废除 3 年极速入籍后的现行 `3 年 §16a + 2 年 §18a = 5 年` 路径及单一国籍注意事项）
  8. **【中长期跟踪】居留法 §18a 技术工签转换、配偶家庭团聚 (§30) 与新西兰绿名单跨国备选档案**（对比 §16a 学徒期住房/收入限制 vs §18a 转正后免等待期/免 A1/免费家庭医保红利，以及德国护照衔接新西兰 WHV 与 MTR/MTL/ATA/护理 Green List Tier 1 注册要求）
- **三视图 + 内联红绿 Diff**：
  - **双语精读视图**：左侧章节锚点目录 + 顶部关键指标卡 + 交互式核对清单（自动保存勾选进度）+ 逐节中文结构化提炼与德语原文对照。
  - **改动高亮模式（Diff Mode）**：顶部展示「本次修订要点卡」，正文内联渲染结构化 `diff_blocks`（红色删除线展示旧版条文/金额，绿色高亮块展示新版条文/金额，未改动段落清爽折叠或灰阶衬底）。
  - **原件存档预览与溯源栏**：内置 PDF 原件在线预览器（`<object>` / `<iframe>` + 新窗口打开与一键下载 PDF / 原文快照），文档头部固定展示原始官网直链、最后核验时间、内容哈希与采集通道状态。

### 4.2 模块二：政策变动监控与多版本历史档案馆（Policy Archive）
- **反爬与编码噪声过滤器（`scripts/watch_policies.py`）**：
  - 内置 WAF / 反爬挑战页指纹识别（`Verifying your browser`, `Radware`, `Incident ID`, `cf-challenge`, `captcha`, `Access Denied` 等）：一旦命中立即中止覆盖，状态记为 `waf_protected`，保留上一版干净归档。
  - 统一执行 `html.unescape()` + Unicode NFC 归一化 + 空白符折叠，彻底消除 `&nbsp;` / `&uuml;` 与 `ü` 之间的伪编码 Diff。
- **双维度检索 + 任意两版实时对比**：
  - 左侧/顶部按**具体监控信息源**筛选，展示该信源完整的历史归档时间轴（如 `2025-04-01`、`2025-10-30`、`2026-05-01`、`2026-12-19`）。
  - 点击任一历史日期即可阅读当天的完整存档快照；通过顶部**版本对比选择器（旧版日期 A ↔ 新版日期 B）**，前端利用内置 LCS 行级 Diff 引擎实时渲染任意两个历史版本间的逐行红删绿增对比，并展示对应的风险等级（高/中/低）与中文 BME 影响评估。

### 4.3 模块三：全量双语 BME 岗位雷达（Job Radar）
- **全分页采集与增量详情拉取（`scripts/fetch_jobs.py`）**：
  - 彻底移除 `sample` 假数据；对 BA `pc/v6/jobs`（`angebotsart=4`）执行多页循环拉取（`size=100`），跨关键词按 `refnr` 去重。
  - 工业类查询（机电/电子/精密机械/工业机械）增加**医械领域相关性过滤器**：雇主名、职位名或详情全文必须命中医疗器械/光学/实验室/医院工程相关德语词根（如 `medizin`, `klinik`, `health`, `pharma`, `labor`, `optik`, `diagnostik`, `chirurg`, `dental`, `orthopäd`, `biotech`, `sensor`, `strahl`, `endoskop`, `zeiss`, `dräger`, `siemens healthineers`, `b. braun`, `storz`, `sartorius`, `eppendorf`, `roche`, `fresenius`, `ottobock`, `erbe`, `biotronik`, `getinge`, `löwenstein` 等），杜绝普通汽车修理或建筑电工混入。
  - 对每个去重岗位调用 `pc/v4/jobdetails/{base64(refnr)}` 获取完整德语全文 `stellenangebotsBeschreibung`、邮编 `plz`、学历要求 `geforderterBildungsabschluss` 与外部直申链接；使用本地持久化缓存 `data/job_cache/details_cache.json`（按 `refnr + aenderungsdatum` 校验），增量更新极快。
  - 自动维护岗位生命周期：记录 `first_seen_at`、`published_at`，计算**全德当前有效岗位总数**与**近 7 日新增岗位数**；若历史有效岗位在最新全量扫描中已下架则标记 `status: "expired"`（默认列表展示有效岗，可切换查看近期下架归档）。
- **全字段德中双语清洗与地址修复**：
  - 修复城市重复州名 Bug：自动剥离 `city` 尾部的 `, Bayern` 等冗余州名，结合内置的 **德国 16 联邦州 + 250+ 高频城市 + 医院/医械机构词根中德词典**（以及可选 Gemini 批量增补），输出规范双语地址（如 `90766 Fürth, Bayern · 菲尔特，巴伐利亚州`）与双语机构名称 + 精确机构属性标签（`大学附属医院` / `公立及教区综合医院` / `知名医械与光学名企` / `医械及实验室科技企业` / `医疗护理机构`）。
  - 基于真实 `stellenangebotsBeschreibung` 提取中文结构化四要素：① **培养内容与科室职责**、② **入学窗口与学制**、③ **学历与德语要求**、④ **真实企业福利**（宿舍、交通补贴、年终奖、设备配发、转正保障），并在抽屉内支持一键展开完整德语招工原文，零半截断句。
- **实标薪资 vs 协议参考薪资严格分离 + §16a 安全度指示器**：
  - `salary_source`:
    - `'stated'`：从招工德语原文中直接正则提取到欧元月薪或 `1./2./3. Ausbildungsjahr` 津贴阶梯；
    - `'tariff_reference'`：原文未直接写数字，但原文点明适用协议（如 `TVAöD`、`TVA-L`、`AVR`、`TV-Ärzte/Uniklinik`、`IG Metall`）或雇主属于明确的公立大学医院/市政医院，按最新协议表给出 1–3 年参考阶梯并明确标注“行业协议参考”；
    - `'unverified'`：原文既未标明金额也无法确认集体协议，诚实显示“未明示 · 需面试核实”，绝不套用 `~1,230 €` 万金油模板。
  - 直观计算首年税前（及单身约 80% 预估税后净额）与 `1,048 €` 免自保金红线的差额（如 `+320 € 安全缓冲`），分四级色标：`高薪安全 (high_safe)` / `刚过红线 (marginal_safe)` / `低于红线预警 (below_redline)` / `未明示需核实 (unverified)`。
- **多维去通胀梯度评分（`1.0 – 9.8` 分，精确到小数点后 1 位）**：
  - `专业契合度 (0–4.0)` + `机构层级与国际招录成熟度 (0–2.5)` + `薪资透明度与红线安全垫 (0–2.0)` + `入学时间契合度与福利完整度 (0–1.3)`，自然拉开 `6.0 – 9.8` 真实梯度，并在详情抽屉展示四维得分明细。

### 4.4 模块四 & 五：总览驾驶舱、官方源门户、投递 CRM 与 Agent 联动
- **总览驾驶舱（Overview）**：顶部清爽三栏关键指标带（① `§16a` 免自保金红线与 3–4 万 RMB 三段式专款预算底仓卡片；② 18 个月备战进度条与自定义启动日、`M10 B1 / M14 B2` 倒计时及短期见习原则提醒；③ 情报库实时快照：全德有效岗位数、近 7 日新增、核心元文件数与最新政策修订状态），下方左右分栏展示「最新元文件/政策修订速览」+「Top 精选高分双语岗位」+「Gemini 订阅 / NotebookLM 一键周报参谋面板」。
- **官方源门户（Official Portals）**：保留全部 6 大类 29+ 权威直达渠道，采用左侧分类目录 + 右侧宽敞双列清朗卡片，去除冗余“官方/免费”噪音胶囊，并与站内 `Document Hub` 对应元文件建立**「站内精读元文件 ↔ 直达外部官网」双向联动按钮**。
- **本地投递追踪（CRM Drawer / Workspace）**：集成于顶部导航栏右侧常驻入口与岗位雷达联动，支持五阶段流转、核实薪资录入及 UTF-8 BOM CSV / JSON 导入导出备份。

---

## 5. 视觉与排版设计规范（Editorial Research Workbench）

| 维度 | 设计规范 |
| :--- | :--- |
| **色彩体系** | 浅色模式：暖白阅读底色 `#F7F7F5` + 纯白卡片/阅读纸面 `#FFFFFF` + 细边框 `#E5E7EB` + 深墨主字色 `#111827` + 次级字色 `#4B5563` + 德式深青墨绿主品牌色 `#0F4C5C`；支持一键切换深色模式（`#0B0F14` / `#131A22`）。高饱和红绿仅用于 Diff 增删与红线告警。 |
| **字号与行高红线** | 全局基础字号 `15.5px–16px`（行高 `1.7`）；长文档阅读区 `16.5px`（行高 `1.8`）；辅助元信息最小不低于 `13px`（彻底消灭 `10px/11px` 蝇头小字）。 |
| **中德混排与防折行** | `Inter` + `PingFang SC / Noto Sans SC` 无衬线搭配 `JetBrains Mono` 等宽数字；所有金额、日期、倒计时与短标签强制 `tabular-nums whitespace-nowrap`，中文段落启用 `break-words`，彻底杜绝孤字竖向断裂。 |
| **空间、栅格与降噪** | 主容器最大宽度 `max-w-[1440px]`；卡片内边距 `24px–28px`（`p-6` / `p-7`），栅格间距 `24px`（`gap-6`）；卡片网格最多 2 列；每张卡片徽标 ≤ 3 个；长文本详情统一收纳进右侧宽幅滑出抽屉（`max-w-3xl`）。 |
| **一级导航（5 模块）** | 顶部固定通栏：`1. 总览驾驶舱` · `2. 官方文件库` · `3. 政策历史档案` · `4. BME 岗位雷达` · `5. 官方源门户` + 右侧工具区（`投递追踪 CRM`、深浅色切换、刷新）。 |
