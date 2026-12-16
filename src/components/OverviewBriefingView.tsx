import React, { useState } from 'react';
import {
  ArrowRight,
  BookOpen,
  Bot,
  CheckCircle2,
  Copy,
  ExternalLink,
  FileCode2,
  Link2,
  ShieldAlert,
  Sparkles,
  Wallet,
} from 'lucide-react';
import { CrmItem, JobsPayload, PolicyPayload, ViewTab } from '../types/intel';
import { PrepTimelineMetrics } from '../utils/timeline';
import { buildWeeklyAdvisorPrompt, resolveAgentExportUrls } from '../utils/prompts';

interface OverviewBriefingViewProps {
  jobsData: JobsPayload | null;
  policyData: PolicyPayload | null;
  briefingMarkdown: string;
  timeline: PrepTimelineMetrics;
  crmItems: CrmItem[];
  onNavigate: (tab: ViewTab) => void;
  onToast: (msg: string) => void;
  onQuickCopyJobPrompt: (jobId: string) => void;
}

const ROADMAP_PHASES = [
  {
    phase: 'Phase 1 · 第 1–6 个月',
    title: '德语零基础 → A2 筑基 & 专业词汇储备',
    budget: '预算消耗：~1,500 RMB（教材与词典软件）',
    tasks: [
      '跟完免费官方主线《DW Nicos Weg》A1 + A2 与《vhs-Lernportal》基础语法；',
      '大三/大四上保持 BME 本科专业课无挂科，整理医学影像、模电传感器与检验仪器德语术语卡；',
      '在 Anabin 核查本科高校 H+ 状态，提前了解目标州中学/大学阶段学历等效认证规则。',
    ],
  },
  {
    phase: 'Phase 2 · 第 7–10 个月（核心卡点 1）',
    title: '月末考出德语 B1 · 抢占德国秋招早鸟窗口',
    budget: '预算消耗：~3,500 RMB（歌德/telc B1 考费 + 公证翻译费）',
    tasks: [
      '提前 2 个月锁定歌德 / telc / ÖSD B1 考位，第 10 个月末务必拿到 B1 成绩单；',
      '德国大医院（Charité/LMU/UKHD）与医械名企（Siemens/Dräger/Zeiss）常提前 10–12 个月开放次年 8/9 月席位；',
      '用本平台一键生成德语 Anschreiben 与 Lebenslauf，启动第一批“B1 证书 + B2 在读计划”直投。',
    ],
  },
  {
    phase: 'Phase 3 · 第 11–14 个月（核心卡点 2）',
    title: '远程德语视频面试 & 月末考出德语 B2 换正式合同',
    budget: '预算消耗：~3,500 RMB（B2 官方考费 + 1v1 面试口语模考）',
    tasks: [
      '密集参加 Teams / Zoom 德国雇主面试，用 Kununu 排雷非集体协议低薪企业；',
      '严格核验合同（Ausbildungsvertrag）首年税前月薪 ≥ 1,048 €（§16a 免冻结自保金红线）；',
      '第 14 个月末考出德语 B2，补齐医院 MTR/MTL/OTA/ATA 学校要求的语言与学历认证件。',
    ],
  },
  {
    phase: 'Phase 4 · 第 15–18 个月',
    title: 'BA 预批 · Auslandsportal 电子递签 & 毕业赴德',
    budget: '预算消耗：~22,000–28,000 RMB（签证保险、单程机票、WG 押金一押一租、首月生活备用金）',
    tasks: [
      '请雇主 HR 协助向德国联邦就业局申请预批函（Vorabzustimmung），并在 digital.diplo.de 线上预审递签；',
      '优先申请大学医院员工宿舍（Personalwohnheim），或在 WG-Gesucht 视频看房找合租；',
      '6/7 月拿到 BME 本科毕业证，8/9/10 月免自保金轻装赴德开启双元制培训。',
    ],
  },
];

export const OverviewBriefingView: React.FC<OverviewBriefingViewProps> = ({
  jobsData,
  policyData,
  briefingMarkdown,
  timeline,
  crmItems,
  onNavigate,
  onToast,
  onQuickCopyJobPrompt,
}) => {
  const [showRawMd, setShowRawMd] = useState(false);
  const exportUrls = resolveAgentExportUrls();

  const topJobs = (jobsData?.jobs ?? [])
    .filter((j) => j.stipend_status !== 'risk')
    .sort((a, b) => b.bme_match_score - a.bme_match_score)
    .slice(0, 5);

  const handleCopyAdvisorPrompt = async () => {
    const prompt = buildWeeklyAdvisorPrompt(briefingMarkdown, timeline, crmItems);
    try {
      await navigator.clipboard.writeText(prompt);
      onToast('已复制「本周情报 + 18月进度 + CRM概况」完整参谋 Prompt，快去 Gemini 粘贴对话吧！');
    } catch {
      onToast('剪贴板写入受限，请切换至原始 Markdown 视图手动复制');
    }
  };

  const handleCopyNotebookLmUrl = async () => {
    const targetUrl = exportUrls.isLocalhost
      ? exportUrls.githubPagesTemplateBriefing
      : exportUrls.briefingUrl;
    try {
      await navigator.clipboard.writeText(targetUrl);
      if (exportUrls.isLocalhost) {
        onToast('检测到当前为本地预览，已复制 GitHub Pages 标准周报链接模板（替换你的用户名即可导入 NotebookLM）');
      } else {
        onToast('已复制线上 latest_briefing.md 链接，可直接粘贴到 NotebookLM 网站来源中！');
      }
    } catch {
      onToast('复制失败，请手动复制下方链接框地址');
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. Gemini 订阅 & NotebookLM 联动中枢卡片 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-slate-900 px-2.5 py-0.5 text-[11px] font-semibold text-white">
              <Bot className="h-3.5 w-3.5 text-sky-400" />
              <span>AI Agent 联动中枢 · 模块 5</span>
            </div>
            <h2 className="mt-2 text-lg font-bold text-slate-900">
              将自动抓取的留德情报一键喂给你的 Gemini 订阅 / Gem / NotebookLM
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-slate-600">
              后台 GitHub Actions 每次运行后都会自动编译静态接口{' '}
              <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-800">
                /exports/latest_briefing.md
              </code>{' '}
              与{' '}
              <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-800">
                /llms.txt
              </code>
              ，实现零成本后台采集与前台深度对话无缝衔接。
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            <button
              type="button"
              onClick={handleCopyAdvisorPrompt}
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-slate-800"
            >
              <Sparkles className="h-3.5 w-3.5 text-sky-400" />
              <span>复制本周情报给 Gemini 参谋</span>
            </button>

            <button
              type="button"
              onClick={handleCopyNotebookLmUrl}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-xs font-semibold text-slate-800 transition hover:bg-slate-50"
            >
              <Link2 className="h-3.5 w-3.5 text-slate-600" />
              <span>复制 NotebookLM 导入链接</span>
            </button>
          </div>
        </div>

        {/* Agent 接口索引条 */}
        <div className="mt-4 grid grid-cols-1 gap-2.5 rounded-xl border border-slate-200/80 bg-slate-50 p-3 text-xs sm:grid-cols-2">
          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <span className="font-semibold text-slate-700">周报接口 (Briefing MD)：</span>
              <span className="block truncate font-mono text-[11px] text-slate-500">
                {exportUrls.isLocalhost ? exportUrls.githubPagesTemplateBriefing : exportUrls.briefingUrl}
              </span>
            </div>
            <a
              href="./exports/latest_briefing.md"
              target="_blank"
              rel="noopener noreferrer"
              className="shrink-0 rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
            >
              打开原文
            </a>
          </div>

          <div className="flex items-center justify-between gap-2">
            <div className="min-w-0">
              <span className="font-semibold text-slate-700">Agent 标准索引 (llms.txt)：</span>
              <span className="block truncate font-mono text-[11px] text-slate-500">
                {exportUrls.isLocalhost ? exportUrls.githubPagesTemplateLlms : exportUrls.llmsTxtUrl}
              </span>
            </div>
            <a
              href="./llms.txt"
              target="_blank"
              rel="noopener noreferrer"
              className="shrink-0 rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
            >
              查看索引
            </a>
          </div>
        </div>
      </div>

      {/* 2. 双栏情报速览：本周精选高匹配岗位 + 政策/预算风控要点 */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* 左栏 7 列：Top 5 BME 高匹配岗位速览 */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 lg:col-span-7">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div>
              <h3 className="text-sm font-bold text-slate-900">本期 BME 高匹配双元制精选席位</h3>
              <p className="text-xs text-slate-500">
                瞄准 TVAöD 大学医院医技岗与 IG Metall 医械大厂，首年均跨过 1,048 € 免自保金线
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('jobs')}
              className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 hover:text-sky-900"
            >
              <span>全部岗位雷达</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="mt-3 divide-y divide-slate-100">
            {topJobs.map((job) => (
              <div key={job.id} className="flex flex-col justify-between gap-2 py-3 sm:flex-row sm:items-center">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white tabular-nums">
                      {job.bme_match_score}/10
                    </span>
                    <span className="rounded bg-sky-50 px-1.5 py-0.5 text-[11px] font-semibold text-sky-800">
                      {job.category}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                        job.data_origin === 'live'
                          ? 'bg-emerald-50 text-emerald-700'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {job.data_origin === 'live' ? 'BA 实抓' : '示例基准'}
                    </span>
                    {job.estimated_brutto_eur && (
                      <span className="font-mono text-[11px] font-semibold text-emerald-700 tabular-nums">
                        ~{job.estimated_brutto_eur} € 税前
                      </span>
                    )}
                  </div>
                  <div className="mt-1 truncate text-xs font-bold text-slate-900" title={job.title_de}>
                    {job.title_de}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    {job.employer} · {job.city} ({job.title_zh})
                  </div>
                </div>

                <div className="flex shrink-0 items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => onQuickCopyJobPrompt(job.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-slate-700 hover:border-slate-300 hover:bg-slate-100"
                  >
                    <Copy className="h-3 w-3" />
                    <span>动机信 Prompt</span>
                  </button>
                  <a
                    href={job.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                    title="直达官方岗位页"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 右栏 5 列：3–4 万 RMB DIY 预算拆解与黑中介防坑红线 */}
        <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 lg:col-span-5">
          <div>
            <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
              <Wallet className="h-4 w-4 text-slate-900" />
              <h3 className="text-sm font-bold text-slate-900">3–4 万 RMB 纯 DIY 启动资金风控账本</h3>
            </div>

            <div className="mt-3 space-y-2.5 text-xs">
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                <span className="text-slate-700">1. 德语自学 + 歌德/telc B1 & B2 两次考位</span>
                <span className="font-mono font-semibold text-slate-900 tabular-nums">~5,500 RMB</span>
              </div>
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                <span className="text-slate-700">2. 学历公证、海牙附加证明书 (Apostille) 与州认证</span>
                <span className="font-mono font-semibold text-slate-900 tabular-nums">~3,000 RMB</span>
              </div>
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                <span className="text-slate-700">3. §16a 签证费 (75€)、入境医疗险与赴德单程机票</span>
                <span className="font-mono font-semibold text-slate-900 tabular-nums">~6,500 RMB</span>
              </div>
              <div className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2">
                <span className="text-slate-700">4. 落地首月 WG 房租押金 (Kaution) 与首月生活费</span>
                <span className="font-mono font-semibold text-slate-900 tabular-nums">~18,000 RMB</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-2">
                <span className="font-semibold text-emerald-900">5. 冻结自保金 (Sperrkonto) · 因月薪 ≥1,048€</span>
                <span className="font-mono font-bold text-emerald-700 tabular-nums">0 RMB (合法豁免)</span>
              </div>
            </div>
          </div>

          <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-[11px] leading-relaxed text-amber-900">
            <div className="flex items-center gap-1.5 font-bold">
              <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-amber-700" />
              <span>严防黑中介与低薪作坊铁律</span>
            </div>
            <p className="mt-1">
              德国《职业教育法》（BBiG）严禁向学徒收取培训费或签天价违约金；国内所谓“8–15 万包办德国双元制”只是把公开免费的联邦就业局/医院官网岗位做信息差倒卖。坚持直投公立医院与集体协议医械厂即可零中介费上岸。
            </p>
          </div>
        </div>
      </div>

      {/* 3. 18 个月备战四阶段执行路线图 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900">18 个月 DIY 备战四阶段战术路线图</h3>
            <p className="text-xs text-slate-500">
              紧扣「M10 德语 B1 抢秋招早鸟」与「M14 德语 B2 换正式合同递签」双核心里程碑
            </p>
          </div>
          <span className="rounded-full bg-slate-100 px-3 py-1 font-mono text-xs font-medium text-slate-700">
            毕业目标日：{timeline.gradTargetDateStr}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {ROADMAP_PHASES.map((item, idx) => (
            <div key={item.phase} className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-4">
              <div>
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[11px] font-bold text-sky-700">{item.phase}</span>
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-slate-200 font-mono text-[10px] font-bold text-slate-700">
                    {idx + 1}
                  </span>
                </div>
                <h4 className="mt-1.5 text-xs font-bold text-slate-900">{item.title}</h4>
                <ul className="mt-2.5 space-y-1.5 text-[11px] leading-relaxed text-slate-600">
                  {item.tasks.map((t) => (
                    <li key={t} className="flex items-start gap-1.5">
                      <CheckCircle2 className="mt-0.5 h-3 w-3 shrink-0 text-slate-400" />
                      <span>{t}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div className="mt-3 border-t border-slate-200/80 pt-2 text-[10px] font-medium text-slate-500">
                {item.budget}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 4. 自动生成的结构化周报面板 (latest_briefing.md) */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-slate-900" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Agent 可读情报周报预览（<code>public/exports/latest_briefing.md</code>）
              </h3>
              <p className="text-xs text-slate-500">
                最新政策状态：{policyData?.meta.overall_status_label ?? '正常'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowRawMd((v) => !v)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <FileCode2 className="h-3.5 w-3.5" />
              <span>{showRawMd ? '收起原始 Markdown' : '查看原始 Markdown'}</span>
            </button>
            <button
              type="button"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(briefingMarkdown);
                  onToast('已复制 latest_briefing.md 纯 Markdown 原文');
                } catch {
                  onToast('复制受限，请展开原始 Markdown 手动复制');
                }
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <Copy className="h-3.5 w-3.5" />
              <span>复制周报原文</span>
            </button>
          </div>
        </div>

        {showRawMd ? (
          <pre className="mt-3 max-h-96 overflow-auto rounded-xl border border-slate-200 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-100">
            {briefingMarkdown || '正在加载 latest_briefing.md ...'}
          </pre>
        ) : (
          <div className="mt-3 rounded-xl border border-slate-200/80 bg-slate-50/60 p-4 text-xs leading-relaxed text-slate-700">
            <div className="whitespace-pre-wrap font-sans">
              {briefingMarkdown
                ? briefingMarkdown.slice(0, 1400) + (briefingMarkdown.length > 1400 ? '\n\n...（点击右上角「查看原始 Markdown」或「复制本周情报给 Gemini 参谋」获取完整表格与全部条目）' : '')
                : '正在加载 latest_briefing.md ...'}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
