# Ausbildung-BME-Hub · 德国双元制（Ausbildung）生医工个人情报中枢

> **100% 零成本托管（GitHub Pages + GitHub Actions + Google Gemini Free Tier）**  
> 专为国内**生物医学工程（Biomedical Engineering, BME）**本科在读生打造的**纯 DIY 德国企业/大学医院双元制（Ausbildung）**情报导航、§16a 免自保金政策变动监控、联邦就业局岗位雷达与 Gemini / NotebookLM 联动中枢。

---

## 一、 核心业务风控基线（产品筛选逻辑）

1. **§16a 免自保金薪资红线**：依据德国驻华使馆 §16a 职业培训签证要求，培训首年税前月薪 **≥ 1,048 欧元**（或净收入 **≥ 822 欧元**）即可直接凭培训合同证明生活费，**免冻结近万欧自保金（Sperrkonto）**。
2. **DIY 总启动预算底线**：严控在 **30,000 – 40,000 RMB**（仅覆盖语言官方考位、公证认证、签证机票、首月 WG 租房押金与备用金），坚决绕开收费 8–15 万的黑中介与非集体协议低薪手工作坊。
3. **18 个月双核心里程碑**：
   - **第 10 个月末**：考出德语 **B1**（赶毕业前一年德国大医院与医械名企秋招早鸟网申窗口）；
   - **第 14 个月末**：考出德语 **B2**（换取正式 `Ausbildungsvertrag` 并通过外交部 `Auslandsportal` 线上预审递签）。
4. **重点瞄准高津贴岗位矩阵**：
   - **公立/大学医院医疗技术岗（TVAöD / TVA-L 高津贴，首年普遍 >1,215 €）**：`MTR`（放射医学技术）、`MTL`（医学检验分析）、`OTA`（手术室技术助理）、`ATA`（麻醉技术助理）；
   - **医械工业企业岗（IG Metall 金属电气高津贴，限定 Medizintechnik）**：`Mechatroniker/in`、`Elektroniker/in für Geräte und Systeme`、`Industriemechaniker/in`、`Feinwerkmechaniker/in`；
   - **高薪高过签保底方向**：`Pflegefachmann/-frau`（大学医院临床护理，首年 ~1,340 €）。

---

## 二、 本地快速预览与测试指南

本仓库自带**高保真基准示例数据（已清晰标注 `📘 示例数据 Sample`）**，即使不配置任何 API Key，克隆后也能在 1 分钟内预览全部 5 大功能模块。

### 1. 启动前端界面（Node.js 18+）

```bash
# 1. 安装前端依赖
npm install

# 2. 启动本地热更新开发服务器（默认 http://localhost:5173）
npm run dev

# 3. 验证生产环境静态构建（输出至 dist/）
npm run build
npm run preview
```

### 2. 本地测试后台 Python 采集与清洗管道（Python 3.9+）

> **SDK 说明**：本项目严格使用 Google 官方新版 SDK `google-genai`（默认模型 `gemini-2.5-flash`，支持通过环境变量 `GEMINI_MODEL` 自由切换），未配置 Key 或触发免费层速率限制时自动优雅降级为德语领域规则引擎，绝不崩溃。

```bash
# 1. 创建虚拟环境并安装依赖（推荐）
python3 -m venv .venv
source .venv/bin/activate
pip install -r scripts/requirements.txt

# 2. 模式 A：本地干跑测试（不发外部请求、不改写数据文件，验证配置、规则引擎与周报渲染）
python3 scripts/run_pipeline.py --dry-run --skip-ai

# 3. 模式 B：无 API Key 实抓测试（真实请求德国联邦就业局 Jobsuche API + 网页快照 Diff，使用本地规则引擎清洗）
python3 scripts/run_pipeline.py --skip-ai --max-per-keyword 5

# 4. 模式 C：开启 Gemini AI 完整结构化清洗测试
export GEMINI_API_KEY="你的_Google_AI_Studio_API_Key"
export GEMINI_MODEL="gemini-2.5-flash"   # 可选，默认即为 gemini-2.5-flash
python3 scripts/run_pipeline.py --max-per-keyword 10
```

---

## 三、 如何在 Google AI Studio 免费申请 `GEMINI_API_KEY`

1. 使用你的 Google 账号登录官方开发者平台：**[Google AI Studio (https://aistudio.google.com/apikey)](https://aistudio.google.com/apikey)**。
2. 点击右上角 **`Create API key`** 按钮，选择创建一个新项目（无需绑定信用卡即可使用 **Free Tier 免费层**）。
3. 复制生成的以 `AIza...` 开头的密钥字符串妥善保存。
4. 免费层下的 `gemini-2.5-flash` 拥有充裕的每日请求配额；本平台采用**增量哈希与职位 `refnr` 缓存去重机制**——政策页面没变不调 AI、历史已清洗过的岗位不重复调 AI，每 3 天定时跑一次仅消耗极少量免费请求。

---

## 四、 GitHub 仓库部署保姆级步骤（全自动 0 成本上线）

将本项目推送到你的 GitHub 仓库（例如命名为 `Ausbildung-BME-Hub`）后，按顺序完成以下 4 步即可永久全自动运行：

### 第 1 步：开启 GitHub Actions 仓库读写权限（关键！）
1. 进入你的 GitHub 仓库主页 → 点击顶部 **`Settings`**。
2. 左侧菜单展开 **`Actions`** → 点击 **`General`**。
3. 滚动到底部 **`Workflow permissions`** 区域：
   - 勾选 **`Read and write permissions`**（允许定时脚本将最新抓取的 JSON 与 Markdown 周报自动 commit 回仓库）；
   - 点击 **`Save`** 保存。

### 第 2 步：开启 GitHub Pages 静态托管
1. 在仓库 **`Settings`** 左侧菜单点击 **`Pages`**。
2. 在 **`Build and deployment`** → **`Source`** 下拉框中，将默认的 `Deploy from a branch` 修改为 **`GitHub Actions`**。
   > `vite.config.ts` 与 `.github/workflows/deploy.yml` 已自动处理子路径 `VITE_BASE_PATH`（如 `/Ausbildung-BME-Hub/`），无需手动改任何路径代码！

### 第 3 步：配置仓库 Secrets（密钥与可选推送）
进入仓库 **`Settings`** → **`Secrets and variables`** → **`Actions`** → 点击 **`New repository secret`**，按需添加：

| Secret 名称 | 是否必填 | 用途说明 |
| :--- | :---: | :--- |
| `GEMINI_API_KEY` | 强烈推荐 | Google AI Studio 免费申请的 Key；若不填，流水线依然正常抓取并自动降级为规则清洗 |
| `GEMINI_MODEL` | 可选 | 默认使用 `gemini-2.5-flash`，也可在 Variables 中改为其他可用模型名 |
| `FEISHU_WEBHOOK_URL` | 可选 | 飞书群自定义机器人 Webhook 地址；发现政策变动或 ≥8 分新岗位时自动推送手机通知 |
| `TG_BOT_TOKEN` | 可选 | Telegram Bot Token（需配合 `TG_CHAT_ID` 一起配置，未配置自动静默跳过） |
| `TG_CHAT_ID` | 可选 | 接收 Telegram 推送的个人或频道 Chat ID |

### 第 4 步：首次手动触发采集与部署
1. 点击仓库顶部 **`Actions`** 标签页。
2. 左侧点击 **`Update BME Ausbildung Intelligence`** → 右侧点击 **`Run workflow`** 手动触发首次德国联邦就业局 API 实抓与政策基线快照建立。
3. 采集完成后会自动触发 **`Deploy to GitHub Pages`**，约 1 分钟后即可访问 `https://<你的用户名>.github.io/Ausbildung-BME-Hub/`！此后每 3 天系统自动巡检更新。

---

## 五、 如何与 Gemini 个人订阅 / Gem / NotebookLM 深度联动

每次后台运行后，你的线上站点都会实时暴露两个专为 AI 设计的公开静态端点：
- **最新结构化周报**：`https://<你的用户名>.github.io/<仓库名>/exports/latest_briefing.md`
- **Agent 标准全局索引**：`https://<你的用户名>.github.io/<仓库名>/llms.txt`

### 玩法 1：挂载到 Google NotebookLM 打造专属留德知识库
1. 在本平台首页点击 **「复制 NotebookLM 导入链接」**。
2. 打开 [NotebookLM](https://notebooklm.google.com/) 新建笔记本 → 点击 **添加来源 (Add Source) → 网站 (Website)**，粘贴刚刚复制的 `.../exports/latest_briefing.md` 链接（同时建议上传你的本科成绩单、德语简历草稿与德国驻华使馆 §16a 官方 PDF）。
3. 你可以随时让 NotebookLM 结合你的真实课程成绩单对比周报中的新岗位，甚至一键生成**中德双语模拟面试播客音频**通勤磨耳朵！

### 玩法 2：配置专属 Gemini Gem（留德双元制私人参谋）
1. 打开你的 Gemini 网页版订阅 → 左侧进入 **Gem 管理器 → 创建新 Gem**（命名为：`德国双元制 BME 参谋`）。
2. 在 Gem 指令中写入：
   > “你是我的德国双元制（Ausbildung）DIY 申请首席顾问。我是国内生物医学工程（BME）本科在读生，严守 §16a 免自保金月薪红线（首年税前 ≥1,048€）与 3–4 万 RMB 总预算，主攻公立大学医院 MTR/MTL/OTA/ATA 与医械企业机电电子岗。每次我将从我的 `Ausbildung-BME-Hub` 面板粘贴最新周报或具体岗位 Prompt 给你，请用务实、精准的德国职场标准协助我打磨 DIN 5008 德语 Anschreiben 并进行面试压力测试。”
3. 日常使用时：
   - 每周在平台首页点一次 **「复制本周情报给 Gemini 参谋」** 粘贴给该 Gem 做周度排期；
   - 看到心仪新岗位时，在岗位卡片点 **「复制动机信/面试 Prompt」** 粘贴给该 Gem，30 秒产出针对该医院/医械厂的定制化德语申请文书！

### 玩法 3：本地投递 CRM 安全备份
由于采用 100% 静态零服务器架构，「我的投递追踪」与「18 个月启动日期」保存在你的浏览器 `localStorage` 中。每次批量更新投递状态后，建议在「我的投递追踪」页面点击 **「导出 JSON」** 或 **「导出 CSV」** 保存一份到本地网盘，换电脑或清缓存后随时可一键 **「导入 JSON/CSV」** 无损恢复。
