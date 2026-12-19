# Ausbildung-BME-Hub 2.0 · 德国双元制（Ausbildung）生医工官方元文件与岗位研究台

> **100% 零服务器成本（GitHub Pages + GitHub Actions + Google Gemini Free Tier）**  
> 专为国内**生物医学工程（Biomedical Engineering, BME）**本科在读生打造的**纯 DIY 德国企业 / 大学医院双元制（Ausbildung，免 APS 审核）**一手官方元文件站内阅读与红绿 Diff 系统、多版本政策历史档案馆、全德双语岗位雷达与 Gemini / NotebookLM 联动工作台。

---

## 一、 v2.0 核心架构与业务红线

1. **官方一手元文件库（Document Hub & Inline Diff）**：站内直接收录并结构化解析 8 大核心官方文件（德国驻华使领馆 §16a 须知与法条、Auslandsportal 线上递签清单、TVAöD & TVA-L 2026–2028 学徒集体薪资表、BIBB & MTBG 培训条例、Make it in Germany 指南、Anabin 州级学历等效认证指引、StAG §10 五年入籍与 §18c 两年永居条款、§18a 配偶团聚与新西兰绿名单跨国备选档案），支持**双语精读、红绿内联 Diff 改动高亮与站内矢量存档 PDF 预览/下载**。
2. **多版本政策历史档案馆（Policy Archive）**：按 `public/archive/policies/<source_id>/<YYYY-MM-DD>.json` 永久留存每次修订快照，内置反爬挑战页（WAF/Radware）熔断与德语 ISO-8859-1 无损解码，支持**按信源 × 按时间轴回溯及任意两个历史版本跨期逐行红绿 Diff 对比**。
3. **全量双语 BME 岗位雷达（Job Radar · 0 假数据）**：彻底清除一切示例假数据，打通德国联邦就业局（BA）`pc/v6/jobs` 全分页检索与 `pc/v4/jobdetails` 单岗完整德语全文拉取（按 16 分片存储于 `public/data/jobs_details/`），严格分离**「招工原文实标津贴」**与**「集体协议参考薪资」**，精确排除需 APS 的 `Duales Studium` 与非医械杂音，提供全字段德中双语职位、机构、城市联邦州邮编、培养职责、福利（含宿舍识别）及四维去通胀评分。
4. **极限现金流与 §16a 免自保金红线**：总启动预算锁死 **30,000 – 40,000 RMB**（德语考证 8k–11k / 公证签证机票 6k–8k / 首月押金生存底仓 16k–21k 元）；锚定首年税前 **≥ 1,048 € / 月**（参考净额 ≥ 822–992 €）免开冻结自保金账户（Sperrkonto）。

---

## 二、 本地快速启动与自动化流水线使用指南

### 1. 前端研究工作台预览与构建（Node.js 18+）

```bash
npm install
npm run dev      # 启动本地开发预览
npm run build    # TypeScript 严格校验并打包至 dist/（自动兼容 GitHub Pages 子路径）
```

### 2. Python 采集、双语解析与本地原件一键入库（Python 3.9+）

```bash
# 推荐在虚拟环境中安装依赖（即使在无第三方包的裸 Python 3.9 环境下，核心采集与 PDF 归档亦内置标准库无损回退）
python3 -m venv .venv
source .venv/bin/activate
pip install -r scripts/requirements.txt

# 1) 干跑自检（不改写磁盘、不请求外网，验证双语地址清洗、薪资提取与模板渲染）
python3 scripts/run_pipeline.py --dry-run --skip-ai

# 2) 全德多页实抓构建（自动增量复用详情缓存，可选配置 GEMINI_API_KEY 启用 gemini-2.5-flash 增量润色）
python3 scripts/run_pipeline.py

# 3) 方案 A 本地权威原件一键入库（当你从使馆或受反爬保护门户下载了最新版 PDF / HTML 时）
python3 scripts/ingest_doc.py --source diplo-china-16a --file /path/to/latest_16a.pdf --label "2027 最新版 §16a 须知"
```

---

## 三、 数据与档案目录结构

- `public/docs/files/`：归档官方原始文件（矢量存档 `.pdf` 与纯净原文 `.txt`）。
- `public/docs/parsed/`：结构化双语文档 JSON（含章节目录、关键数值红线卡、核对清单与内联 Diff 块）。
- `public/archive/policies/<source_id>/`：按信息源分目录、按日期命名的多版本历史完整快照。
- `public/data/jobs.json` & `public/data/jobs_details/shard_0..f.json`：全德真实有效岗位索引与按需加载的完整双语职责及德语招工原文分片。
- `public/exports/latest_briefing.md` & `public/llms.txt`：供 Gemini 订阅、Gem 与 NotebookLM 直读的静态情报接口。
