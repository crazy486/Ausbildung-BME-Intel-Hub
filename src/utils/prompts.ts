import { CrmItem, JobDetailRecord, JobItem } from '../types/intel';
import { PrepTimelineMetrics } from './timeline';

export type JobPromptMode = 'full_bundle' | 'anschreiben' | 'interview' | 'hr_inquiry';

export function buildJobGeminiPrompt(
  job: JobItem,
  timeline: PrepTimelineMetrics,
  mode: JobPromptMode = 'full_bundle',
  detail?: JobDetailRecord | null
): string {
  const profileBlock = `【我的申请者背景（真实人设，请勿虚构不存在的经历）】
- 学历专业：中国全日制本科生物医学工程（Biomedical Engineering, BME）在读，预计 ${timeline.gradTargetDateStr} 前后本科毕业（当前处于 18 个月备战周期的「${timeline.currentPhaseLabel}」，距 B1 节点 ${timeline.daysToB1} 天，距 B2 节点 ${timeline.daysToB2} 天）。
- 核心专业底子：修读过医学影像物理（CT/MRI/超声原理）、模拟与数字电子技术、生物医学传感器与医疗仪器、临床检验分析仪器基础、人体解剖与生理学、C/Python 数据处理及实验室硬件调试。
- 申请定位：纯 DIY 申请德国双元制职业培训（betriebliche / schulisch-betriebliche Berufsausbildung，免 APS 审核，绝非申请硕士或 Duales Studium，不通过任何中介）。
- 签证与资金风控红线：总预算锁死 3–4 万 RMB；依据德国驻华使馆 §16a AufenthG 要求，首年培训津贴需 ≥ 1,048 € 税前（净收入参考 ≥ 822–992 €）即可免开冻结自保金账户（Sperrkonto）。`;

  const descExcerpt = detail?.full_description_de
    ? detail.full_description_de.slice(0, 1400)
    : job.zh_summary;

  const jobBlock = `【目标岗位与雇主一手情报】
- 德语岗位原名：${job.title_de}
- 中文岗位译名：${job.title_zh}（赛道：${job.category} | BME 综合匹配分：${job.bme_match_score}/10）
- 雇主机构：${job.employer}（${job.employer_zh} · ${job.institution_label}）
- 所在区位：${job.location_de}（${job.location_zh}）
- 计划开班日期（Ausbildungsbeginn）：${job.start_date}
- 薪资与 §16a 免自保金评估（${job.salary_source_label}）：${job.stipend_safety_note}
- 官方招工原文摘录：
${descExcerpt}
- 官方申请链接：${job.url}`;

  if (mode === 'anschreiben') {
    return `请你担任资深德国医疗/医械行业 HR 顾问兼母语级德语求职文书专家，根据以下信息为我量身定制一封高命中率的德国双元制申请动机信（Bewerbungsanschreiben）：

${profileBlock}

${jobBlock}

【撰写要求】
1. 严格遵循德国 DIN 5008 商务信函逻辑，篇幅控制在 1 页 A4 纸以内（约 280–360 词），用词克制、真诚、专业，拒绝空洞套话。
2. 精准连接我的 BME 理工医交叉课程/实验动手能力与该岗位（${job.title_de}）日常实操的契合点。
3. **重点化解“学历过高（Überqualifizierung）”顾虑**：自然且有说服力地向德国雇主解释——我为何在 BME 本科毕业后坚定选择德国一线临床/工业实操导向的三年制 Ausbildung，并表达毕业后长期留在该机构（${job.employer}）工作的强烈意愿。
4. 清晰交代我的德语考证时间表（B1 -> B2）及线上远程视频面试可用性。
5. 输出格式：先给出完整地道德语版（留出 \`[我的姓名/日期/具体实验项目]\` 填空槽位），再附上逐段中文对照与修改提示。`;
  }

  if (mode === 'interview') {
    return `请你担任 ${job.employer} 的双元制培训负责人（Ausbildungsleitung / Fachabteilung），针对我申请「${job.title_de}」岗位进行一场高度拟真的德语视频面试特训：

${profileBlock}

${jobBlock}

【特训要求】
1. 列出这场面试最可能被问到的 **6 个高频核心问题**（必须包含：① 为什么拥有中国 BME 本科学位还要来德国读 Ausbildung？② 对 ${job.category} 日常轮班/车间或临床体力与团队协作的认知？③ 为什么选择 ${job.employer} 和 ${job.city}？④ 专业技术基础追问；⑤ 德语沟通与跨文化适应；⑥ 签证与入职时间衔接）。
2. 为每个问题提供 **B1+/B2 水平自然口语化、逻辑严密的德语高分回答模板** + **中文解析** + **绝对不能踩的回答雷区**。
3. 最后给出 3 个我可以在面试结尾反问德国面试官的高水准德语问题（涵盖带教轮转机制、联邦就业局 Vorabzustimmung 预批配合及转正发展）。`;
  }

  if (mode === 'hr_inquiry') {
    return `请帮我用礼貌、简洁、地道的商务德语起草一封发给 ${job.employer} 招聘团队的投递前咨询邮件（Kurzanfrage vor der Bewerbung）：

${profileBlock}

${jobBlock}

【邮件需礼貌确认的 3 个核心问题】
1. 该 ${job.start_date} 开学的「${job.title_de}」席位是否欢迎来自中国、具备 BME 背景且无需中介的国际直接申请者（Direktbewerber aus dem Nicht-EU-Ausland）？
2. 若在网申阶段先提交歌德/telc B1 证书 + B2 在读证明，并在入职递签前补交 B2 证书，是否符合贵司筛选流程？
3. 顺带得体确认首年培训津贴（Ausbildungsvergütung im 1. Lehrjahr）是否按集体协议执行（因使馆 §16a 签证免自保金要求 ≥ 1,048 € brutto）。
请提供德语邮件标题（Betreff）、正文及中文对照。`;
  }

  // 默认 full_bundle：一键复制「动机信 + 模拟面试」完整协作包
  return `请你作为我的「德国双元制（Ausbildung）申请首席德语顾问与面试教练」，结合我的生医工背景与下方岗位情报，一次性帮我输出【定制德语动机信 Anschreiben】+【核心面试攻防清单】：

${profileBlock}

${jobBlock}

【请分两部分输出】
### 第一部分：定制德语 Anschreiben（动机信）+ 中文对照
- 遵循德国职场克制务实风格（约 300 词），将我的 BME 课程实操基础与「${job.title_de}」核心技能精准挂钩；
- 重点主动消解德国 HR 对本科生申请双元制的「Überqualifizierung（高学历顾虑）」，强调对德国双元制扎实一线技术培养与长期留任 ${job.employer} 的认同；
- 明确说明德语 B1/B2 考证节点、签证 §16a 自理认知及随时可参加线上视频面试（Teams/Zoom）。

### 第二部分：针对该雇主的 5 道必考德语面试题与高分口语模板
- 包含“为何不读硕士而选 Ausbildung”、“对 ${job.category} 具体实操苦累度的预期”、“为何选择 ${job.city} 的 ${job.employer}”等尖锐问题，给出 B2 口语水平好背诵的德语回答与避坑提示；
- 若该岗位薪资状态非明确集体协议，请附带一句面试结尾礼貌核实首年税前津贴是否 ≥ 1,048 €（§16a 免自保金线）的德语话术。`;
}

export function buildWeeklyAdvisorPrompt(
  briefingMarkdown: string,
  timeline: PrepTimelineMetrics,
  crmItems: CrmItem[]
): string {
  const stageCounts = crmItems.reduce<Record<string, number>>((acc, item) => {
    acc[item.stage] = (acc[item.stage] || 0) + 1;
    return acc;
  }, {});

  const crmSummary =
    crmItems.length === 0
      ? '尚未添加追踪岗位（准备从本周精选岗位与 VUD/BVMed 名录中建库）'
      : `共追踪 ${crmItems.length} 个岗位（${Object.entries(stageCounts)
          .map(([k, v]) => `${k}: ${v}`)
          .join(' | ')}）`;

  return `请你担任我的「留德双元制（BME 方向）私人战略参谋」。以下是我当前的 18 个月 DIY 备战进度、本地投递 CRM 状态以及我个人情报中枢自动生成的最新周报，请帮我做本周复盘与行动排期：

【我的实时备战仪表盘】
- 备战启动日：${timeline.startDateStr}（当前进度：${timeline.progressPercent}% | ${timeline.currentPhaseLabel}）
- 距第 10 月末德语 B1 节点：${timeline.daysToB1} 天（目标日：${timeline.b1TargetDateStr}）
- 距第 14 月末德语 B2 节点：${timeline.daysToB2} 天（目标日：${timeline.b2TargetDateStr}）
- 距第 18 月末毕业赴德节点：${timeline.daysToGrad} 天（目标日：${timeline.gradTargetDateStr}）
- 本地 CRM 投递追踪概况：${crmSummary}

【平台自动采集最新情报周报（latest_briefing.md）】
${briefingMarkdown}

---
【请帮我输出本周参谋决策】
1. **红线与风险诊断**：结合最新政策监控与我的剩余天数，指出我当前最大的潜在瓶颈（语言进度 / 学历等效认证周期 / 秋招窗口期 / 预算与免自保金线）。
2. **Top 3 优先锁定岗位点评**：从周报岗位中挑出最值得我优先深挖或准备直投文书的 3 个席位，告诉我针对每家雇主最该突出的 BME 课程亮点。
3. **未来 7 天可执行清单（Checklist）**：按「德语学习（精确到职场德语素材）+ 岗位建库/文书打磨 + 材料合规准备」给出极简、可落地的每日/每周行动项。`;
}

export interface AgentExportUrls {
  isLocalhost: boolean;
  briefingUrl: string;
  llmsTxtUrl: string;
  githubPagesTemplateBriefing: string;
  githubPagesTemplateLlms: string;
}

export function resolveAgentExportUrls(): AgentExportUrls {
  const { origin, pathname, hostname } = window.location;
  const isLocalhost = hostname === 'localhost' || hostname === '127.0.0.1' || hostname.endsWith('.local');

  // 兼容带 /index.html 或子目录结尾的路径
  const cleanDir = pathname.replace(/\/index\.html$/i, '').replace(/\/+$/, '');
  const baseUrl = `${origin}${cleanDir}`;

  return {
    isLocalhost,
    briefingUrl: `${baseUrl}/exports/latest_briefing.md`,
    llmsTxtUrl: `${baseUrl}/llms.txt`,
    githubPagesTemplateBriefing: 'https://crazy486.github.io/Ausbildung-BME-Intel-Hub/exports/latest_briefing.md',
    githubPagesTemplateLlms: 'https://crazy486.github.io/Ausbildung-BME-Intel-Hub/llms.txt',
  };
}
