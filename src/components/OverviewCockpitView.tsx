import React from 'react';
import {
  ArrowRight,
  ArrowUpRight,
  BookOpenCheck,
  Calendar,
  Copy,
  FileDiff,
  History,
  Home,
  Link2,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Wallet,
} from 'lucide-react';
import {
  ArchiveIndexPayload,
  CrmItem,
  DocsIndexPayload,
  JobItem,
  JobsPayload,
  PolicyPayload,
  ViewTab,
} from '../types/intel';
import { PrepTimelineMetrics } from '../utils/timeline';
import { buildWeeklyAdvisorPrompt, resolveAgentExportUrls } from '../utils/prompts';

interface OverviewCockpitViewProps {
  docsIndex: DocsIndexPayload | null;
  archiveIndex: ArchiveIndexPayload | null;
  jobsData: JobsPayload | null;
  policyData: PolicyPayload | null;
  briefingMarkdown: string;
  timeline: PrepTimelineMetrics;
  crmItems: CrmItem[];
  onChangeStartDate: (newDate: string) => void;
  onNavigate: (tab: ViewTab) => void;
  onOpenDoc: (docId: string, openInDiffMode?: boolean) => void;
  onSelectJob: (job: JobItem) => void;
  onToast: (msg: string) => void;
}

const TARGET_TRACK_MATRIX = [
  {
    priority: '首选赛道 A',
    track: '公立 / 大学医院医疗技术岗',
    rolesDe: 'MTR · MTL · OTA / ATA',
    salaryRef: '1,341 – 1,491 € / 月',
    protocol: 'TVAöD / TVA-L Gesundheit',
    rationale: '高度契合生医工医学影像、检验仪器与解剖生理课程，签证与面试动机合理性（Plausibilität）最强。',
  },
  {
    priority: '首选赛道 B',
    track: '德国医疗器械制造工业岗',
    rolesDe: 'Mechatroniker/in · Elektroniker/in EGS',
    salaryRef: '1,120 – 1,250 € / 月',
    protocol: 'IG Metall / 医械企业协议',
    rationale: '无临床夜班倒班，直接对接模电传感器与嵌入式调试能力，首年稳跨 §16a 免自保金红线。',
  },
  {
    priority: '高薪保底赛道',
    track: '大学医院临床护理专员',
    rolesDe: 'Pflegefachmann/-frau',
    salaryRef: '1,441 – 1,501 € / 月',
    protocol: 'TVAöD-Pflege / TVA-L Pflege',
    rationale: '席位缺口极大、学徒津贴全德最高；体力与轮班强度较大，文书需严谨衔接临床康复工程背景。',
  },
];

const EIGHTEEN_MONTH_MILESTONES = [
  {
    period: 'M1 – M5',
    title: '德语 0 → A2 筑基 & 学术资产整理',
    detail: '每日稳定投入 3 小时有效德语；梳理 BME 影像/电子/生化实验经历，核查本科院校 Anabin H+ 状态。',
  },
  {
    period: 'M6 – M10',
    title: '关键节点 1：考出歌德/telc B1 · 抢跑秋招网申',
    detail: '第 10 月末拿下 B1 正式证书，凭「B1 证书 + B2 在读计划」提前 10 个月投递次年 8/9 月医院与医械席位；办妥海牙认证。',
  },
  {
    period: 'M11 – M14',
    title: '关键节点 2：直投 80–120 家 · 拿 B2 换正式合同',
    detail: '强化 20+ 轮德语技术与动机模拟面试；第 14 月末考出 B2，同步递交目标医院所在联邦州中学毕业证等效认定。',
  },
  {
    period: 'M15 – M18',
    title: '毕设答辩 · BA 预批 & Auslandsportal 递签离境',
    detail: '请雇主向联邦就业局申请免费 Vorabzustimmung 预批函，在 digital.diplo.de 线上预审通过后录指纹免自保金赴德。',
  },
];

function formatCountdownText(days: number): { text: string; toneClass: string } {
  if (days > 60) {
    return {
      text: `剩余 ${days} 天`,
      toneClass: 'bg-brand-50 text-brand-800 border-brand-200 dark:bg-brand-900/40 dark:text-brand-200 dark:border-brand-700/60',
    };
  }
  if (days > 0) {
    return {
      text: `冲刺 ${days} 天`,
      toneClass: 'bg-amber-50 text-amber-900 border-amber-200 dark:bg-amber-950/50 dark:text-amber-200 dark:border-amber-800/60',
    };
  }
  return {
    text: `已达节点`,
    toneClass: 'bg-emerald-50 text-emerald-900 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-200 dark:border-emerald-800/60',
  };
}

export const OverviewCockpitView: React.FC<OverviewCockpitViewProps> = ({
  docsIndex,
  archiveIndex,
  jobsData,
  policyData,
  briefingMarkdown,
  timeline,
  crmItems,
  onChangeStartDate,
  onNavigate,
  onOpenDoc,
  onSelectJob,
  onToast,
}) => {
  const exportUrls = resolveAgentExportUrls();

  const bruttoRedline = policyData?.meta.redline_brutto_eur ?? 1048;
  const nettoRedline = policyData?.meta.redline_netto_eur ?? 822;
  const nettoUpper = policyData?.meta.redline_netto_upper_eur ?? 992;

  const activeJobs = (jobsData?.jobs ?? []).filter((j) => j.status !== 'expired');
  const activeCount = jobsData?.meta.active_count ?? activeJobs.length;
  const new7dCount = jobsData?.meta.new_last_7d_count ?? activeJobs.filter((j) => j.is_new_7d).length;
  const statedSalaryCount =
    jobsData?.meta.stated_salary_count ?? activeJobs.filter((j) => j.salary_source === 'stated').length;
  const dormCount = jobsData?.meta.dorm_count ?? activeJobs.filter((j) => j.has_dorm).length;

  const topJobs = activeJobs.filter((j) => j.redline_status !== 'below_redline').slice(0, 5);
  const featuredDocs = (docsIndex?.documents ?? []).slice(0, 4);
  const totalDocs = docsIndex?.meta.total_documents ?? 8;
  const totalSnapshots = archiveIndex?.meta.total_snapshots ?? 20;

  const b1Badge = formatCountdownText(timeline.daysToB1);
  const b2Badge = formatCountdownText(timeline.daysToB2);

  const handleCopyAdvisorPrompt = async () => {
    const prompt = buildWeeklyAdvisorPrompt(briefingMarkdown, timeline, crmItems);
    try {
      await navigator.clipboard.writeText(prompt);
      onToast('已复制「最新情报周报 + 18月进度 + 投递概况」参谋 Prompt，可直接粘贴至 Gemini 深度复盘');
    } catch {
      onToast('剪贴板受限，请前往页面底部导出链接查看 Markdown 原文');
    }
  };

  const handleCopyNotebookLmUrl = async () => {
    const targetUrl = exportUrls.isLocalhost
      ? exportUrls.githubPagesTemplateBriefing
      : exportUrls.briefingUrl;
    try {
      await navigator.clipboard.writeText(targetUrl);
      onToast(
        exportUrls.isLocalhost
          ? '已复制线上 GitHub Pages 周报订阅链接，可直接导入 NotebookLM 或 Gemini'
          : '已复制 latest_briefing.md 静态直链，可直接挂载至 NotebookLM'
      );
    } catch {
      onToast('复制失败，请手动复制链接');
    }
  };

  return (
    <div className="space-y-8">
      {/* 1. 研究台刊头（Editorial Masthead）与 Gemini 参谋联动操作区 */}
      <section className="rounded-2xl border border-[#E4E1D8] bg-white p-6 sm:p-8 shadow-[0_1px_3px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-[#151B23]">
        <div className="flex flex-col justify-between gap-6 xl:flex-row xl:items-end">
          <div className="max-w-3xl space-y-2.5">
            <div className="inline-flex flex-wrap items-center gap-2 text-[13px] font-medium text-brand-700 dark:text-sky-300">
              <span className="rounded-md bg-brand-50 px-2.5 py-0.5 font-semibold whitespace-nowrap dark:bg-sky-950/60">
                BME 本科纯 DIY 档案
              </span>
              <span className="text-stone-400">·</span>
              <span className="whitespace-nowrap">企业双元制 Ausbildung（免 APS）</span>
              <span className="text-stone-400">·</span>
              <span className="whitespace-nowrap">零中介一手官方信源</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-stone-900 sm:text-[28px] sm:leading-tight dark:text-slate-100">
              德国生医工双元制一手元文件与岗位研究工作台
            </h1>
            <p className="text-[15.5px] leading-relaxed text-stone-600 dark:text-slate-300">
              把驻华使馆 §16a 签证原件、TVAöD/TVA-L 医院集体薪资阶梯、每次政策修订的红绿 Diff 快照以及全德对口岗位整合于同一工作面，严守 3–4 万人民币启动底仓。
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={() => void handleCopyAdvisorPrompt()}
              className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-4 py-2.5 text-[14.5px] font-semibold text-white shadow-sm transition hover:bg-brand-800 whitespace-nowrap dark:bg-sky-600 dark:hover:bg-sky-500"
            >
              <Sparkles className="h-4 w-4 shrink-0" />
              <span>复制本周简报给 Gemini 参谋</span>
            </button>
            <button
              type="button"
              onClick={() => void handleCopyNotebookLmUrl()}
              className="inline-flex items-center gap-2 rounded-xl border border-[#DCD8CE] bg-[#FAF9F6] px-4 py-2.5 text-[14.5px] font-medium text-stone-800 transition hover:bg-stone-100 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <Link2 className="h-4 w-4 shrink-0 text-stone-500 dark:text-slate-400" />
              <span>复制 NotebookLM 周报源</span>
            </button>
          </div>
        </div>

        {/* 三大核心决策指标卡（宽敞留白，彻底消除孤字折行） */}
        <div className="mt-7 grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* 指标卡 1：§16a 免自保金红线 & 3-4 万 RMB 专款专用底仓 */}
          <div className="flex flex-col justify-between rounded-xl border border-[#E8E5DC] bg-[#FAF9F6] p-6 dark:border-slate-800 dark:bg-[#10151C]">
            <div>
              <div className="flex items-center justify-between gap-3">
                <span className="inline-flex items-center gap-2 text-[14px] font-semibold text-stone-600 whitespace-nowrap dark:text-slate-300">
                  <ShieldCheck className="h-4 w-4 text-emerald-700 dark:text-emerald-400 shrink-0" />
                  §16a 免自保金薪资红线
                </span>
                <button
                  type="button"
                  onClick={() => onOpenDoc('diplo-china-16a', false)}
                  className="text-[13px] font-medium text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                >
                  查须知原件 →
                </button>
              </div>

              <div className="mt-3 flex flex-wrap items-baseline gap-x-3 gap-y-1">
                <span className="font-mono text-2xl font-bold tracking-tight text-stone-900 tabular-nums whitespace-nowrap dark:text-white">
                  ≥ {bruttoRedline.toLocaleString()} €
                </span>
                <span className="text-[14px] text-stone-600 whitespace-nowrap dark:text-slate-400">
                  首年税前 / 月
                </span>
                <span className="text-[13.5px] font-mono text-stone-500 tabular-nums whitespace-nowrap dark:text-slate-400">
                  (参考净额 ≥ {nettoRedline}–{nettoUpper} €)
                </span>
              </div>
            </div>

            <div className="mt-5 space-y-2 border-t border-[#E6E3DA] pt-4 text-[13.5px] text-stone-700 dark:border-slate-800 dark:text-slate-300">
              <div className="flex items-center justify-between gap-2 font-semibold text-stone-900 dark:text-slate-100">
                <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
                  <Wallet className="h-3.5 w-3.5 text-brand-700 dark:text-sky-400" />
                  总预算封顶
                </span>
                <span className="font-mono tabular-nums whitespace-nowrap">30,000 – 40,000 RMB</span>
              </div>
              <div className="flex items-center justify-between gap-2 text-stone-600 dark:text-slate-400">
                <span className="whitespace-nowrap">德语学习与考证</span>
                <span className="font-mono tabular-nums whitespace-nowrap">8,000 – 11,000 元</span>
              </div>
              <div className="flex items-center justify-between gap-2 text-stone-600 dark:text-slate-400">
                <span className="whitespace-nowrap">海牙认证 · 签证 · 机票</span>
                <span className="font-mono tabular-nums whitespace-nowrap">6,000 – 8,000 元</span>
              </div>
              <div className="flex items-center justify-between gap-2 text-stone-600 dark:text-slate-400">
                <span className="whitespace-nowrap">首月押金与生存底仓</span>
                <span className="font-mono tabular-nums whitespace-nowrap">16,000 – 21,000 元</span>
              </div>
            </div>
          </div>

          {/* 指标卡 2：18 个月备战时间轴与短期见习纪律 */}
          <div className="flex flex-col justify-between rounded-xl border border-[#E8E5DC] bg-[#FAF9F6] p-6 dark:border-slate-800 dark:bg-[#10151C]">
            <div>
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-[14px] font-semibold text-stone-600 whitespace-nowrap dark:text-slate-300">
                  <Calendar className="h-4 w-4 text-brand-700 dark:text-sky-400 shrink-0" />
                  18 个月备战轴
                </span>

                <label className="inline-flex items-center gap-1.5 text-[13px] text-stone-600 whitespace-nowrap dark:text-slate-400">
                  <span className="whitespace-nowrap">起点</span>
                  <input
                    type="date"
                    aria-label="设置 18 个月备战启动日期"
                    value={timeline.startDateStr}
                    onChange={(e) => {
                      if (e.target.value) onChangeStartDate(e.target.value);
                    }}
                    className="rounded-lg border border-[#D8D4C8] bg-white px-1.5 py-0.5 font-mono text-[13px] text-stone-800 tabular-nums focus:border-brand-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                  />
                </label>
              </div>

              <div className="mt-3 text-[16px] font-bold text-stone-900 dark:text-white">
                {timeline.currentPhaseLabel}
              </div>

              {/* 刻度进度条 */}
              <div className="mt-3.5">
                <div className="relative h-2.5 w-full overflow-hidden rounded-full bg-stone-200/90 dark:bg-slate-800">
                  <div
                    className="h-full rounded-full bg-brand-700 transition-all duration-300 dark:bg-sky-500"
                    style={{ width: `${Math.min(100, Math.max(3, timeline.progressPercent))}%` }}
                  />
                  <div
                    title="第 10 个月末：德语 B1 证书节点"
                    className="absolute top-0 h-full w-0.5 bg-amber-500"
                    style={{ left: '55.5%' }}
                  />
                  <div
                    title="第 14 个月末：德语 B2 证书节点"
                    className="absolute top-0 h-full w-0.5 bg-emerald-600"
                    style={{ left: '77.8%' }}
                  />
                </div>
              </div>
            </div>

            <div className="mt-5 space-y-2.5 border-t border-[#E6E3DA] pt-4 text-[13.5px] dark:border-slate-800">
              <div className="flex items-center justify-between gap-2">
                <span className="text-stone-700 whitespace-nowrap dark:text-slate-300">
                  <strong>M10 德语 B1</strong>（{timeline.b1TargetDateStr}）
                </span>
                <span className={`rounded-md border px-2 py-0.5 font-mono text-[13px] font-semibold tabular-nums whitespace-nowrap ${b1Badge.toneClass}`}>
                  {b1Badge.text}
                </span>
              </div>
              <div className="flex items-center justify-between gap-2">
                <span className="text-stone-700 whitespace-nowrap dark:text-slate-300">
                  <strong>M14 德语 B2</strong>（{timeline.b2TargetDateStr}）
                </span>
                <span className={`rounded-md border px-2 py-0.5 font-mono text-[13px] font-semibold tabular-nums whitespace-nowrap ${b2Badge.toneClass}`}>
                  {b2Badge.text}
                </span>
              </div>
              <p className="text-[13px] leading-snug text-stone-500 dark:text-slate-400">
                纪律：累计投入 1,000–1,200h（3h/日），寒暑假仅排 2–4 周短期见习，绝不因长实习打断德语。
              </p>
            </div>
          </div>

          {/* 指标卡 3：一手元文件库、历史快照与全德岗位完整度 */}
          <div className="flex flex-col justify-between rounded-xl border border-[#E8E5DC] bg-[#FAF9F6] p-6 dark:border-slate-800 dark:bg-[#10151C]">
            <div>
              <div className="flex items-center justify-between gap-3">
                <span className="inline-flex items-center gap-2 text-[14px] font-semibold text-stone-600 whitespace-nowrap dark:text-slate-300">
                  <TrendingUp className="h-4 w-4 text-brand-700 dark:text-sky-400 shrink-0" />
                  全站一手情报完整度
                </span>
                <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-[13px] font-semibold text-emerald-800 whitespace-nowrap dark:bg-emerald-950/60 dark:text-emerald-300">
                  0 假数据
                </span>
              </div>

              <div className="mt-3 flex flex-wrap items-baseline gap-x-3 gap-y-1">
                <button
                  type="button"
                  onClick={() => onNavigate('jobs')}
                  className="font-mono text-2xl font-bold tracking-tight text-stone-900 hover:text-brand-700 tabular-nums whitespace-nowrap dark:text-white dark:hover:text-sky-400"
                >
                  {activeCount} 条
                </button>
                <span className="text-[14px] text-stone-600 whitespace-nowrap dark:text-slate-400">
                  全德有效对口岗位
                </span>
                <span className="font-mono text-[13.5px] font-semibold text-emerald-700 tabular-nums whitespace-nowrap dark:text-emerald-400">
                  +{new7dCount} 近7日新增
                </span>
              </div>
            </div>

            <div className="mt-5 space-y-2 border-t border-[#E6E3DA] pt-4 text-[13.5px] text-stone-700 dark:border-slate-800 dark:text-slate-300">
              <button
                type="button"
                onClick={() => onNavigate('docs')}
                className="flex w-full items-center justify-between gap-2 rounded-lg px-2 py-1 text-left transition hover:bg-stone-200/50 dark:hover:bg-slate-800"
              >
                <span className="inline-flex items-center gap-2 whitespace-nowrap">
                  <BookOpenCheck className="h-4 w-4 text-brand-700 shrink-0 dark:text-sky-400" />
                  官方一手元文件库
                </span>
                <span className="font-mono font-semibold tabular-nums whitespace-nowrap shrink-0">
                  {totalDocs} 份原件 →
                </span>
              </button>

              <button
                type="button"
                onClick={() => onNavigate('archive')}
                className="flex w-full items-center justify-between gap-2 rounded-lg px-2 py-1 text-left transition hover:bg-stone-200/50 dark:hover:bg-slate-800"
              >
                <span className="inline-flex items-center gap-2 whitespace-nowrap">
                  <History className="h-4 w-4 text-brand-700 shrink-0 dark:text-sky-400" />
                  多版本政策历史档案
                </span>
                <span className="font-mono font-semibold tabular-nums whitespace-nowrap shrink-0">
                  {totalSnapshots} 版快照 →
                </span>
              </button>

              <div className="flex items-center justify-between gap-2 px-2 pt-0.5 text-[13px] text-stone-500 dark:text-slate-400">
                <span className="whitespace-nowrap">实标津贴：{statedSalaryCount} 条</span>
                <span className="inline-flex items-center gap-1 whitespace-nowrap">
                  <Home className="h-3.5 w-3.5 shrink-0" />
                  含宿舍：{dormCount} 条
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. 主体双栏编辑区：左侧「元文件修订速览 + 三大赛道矩阵」，右侧「精选高梯度岗位 + 18月路线图」 */}
      <div className="grid grid-cols-1 gap-8 xl:grid-cols-12">
        {/* 左栏 7/12 */}
        <div className="space-y-8 xl:col-span-7">
          {/* 核心模块直通：官方元文件与近期重大政策修订要点 */}
          <section className="rounded-2xl border border-[#E4E1D8] bg-white p-6 sm:p-7 dark:border-slate-800 dark:bg-[#151B23]">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#ECE9E0] pb-4 dark:border-slate-800">
              <div>
                <h2 className="text-lg font-bold text-stone-900 dark:text-white">
                  官方一手元文件与关键修订速览
                </h2>
                <p className="mt-0.5 text-[14px] text-stone-500 dark:text-slate-400">
                  免跳转外部德语官网翻找，直接在站内阅读双语精炼版、下载存档 PDF 并对比红绿改动条文
                </p>
              </div>
              <button
                type="button"
                onClick={() => onNavigate('docs')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#DCD8CE] bg-[#FAF9F6] px-3.5 py-2 text-[14px] font-semibold text-stone-800 transition hover:bg-stone-100 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
              >
                <span>进入完整文件库 ({totalDocs})</span>
                <ArrowRight className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-5 divide-y divide-[#EFECE4] dark:divide-slate-800">
              {featuredDocs.map((doc) => (
                <article key={doc.id} className="py-5 first:pt-1 last:pb-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-stone-100 px-2.5 py-0.5 text-[13px] font-semibold text-stone-700 whitespace-nowrap dark:bg-slate-800 dark:text-slate-300">
                        {doc.category_label}
                      </span>
                      <span className="font-mono text-[13px] text-stone-500 tabular-nums whitespace-nowrap dark:text-slate-400">
                        {doc.version_tag}
                      </span>
                    </div>

                    <button
                      type="button"
                      onClick={() => onOpenDoc(doc.id, true)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-50/80 px-2.5 py-1 text-[13px] font-semibold text-emerald-900 transition hover:bg-emerald-100 whitespace-nowrap dark:bg-emerald-950/50 dark:text-emerald-300 dark:hover:bg-emerald-900/60"
                    >
                      <FileDiff className="h-3.5 w-3.5 shrink-0" />
                      <span>查看 {doc.diff_count} 处修订 Diff</span>
                    </button>
                  </div>

                  <h3 className="mt-2.5 text-[16.5px] font-bold leading-snug text-stone-900 dark:text-slate-100">
                    <button
                      type="button"
                      onClick={() => onOpenDoc(doc.id, false)}
                      className="text-left hover:text-brand-700 dark:hover:text-sky-400"
                    >
                      {doc.zh_title}
                    </button>
                  </h3>

                  <p className="mt-1.5 text-[14.5px] leading-relaxed text-stone-600 dark:text-slate-300">
                    {doc.update_summary.zh_headline}
                  </p>

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-2">
                      {doc.key_metrics.map((m) => (
                        <span
                          key={m.label}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-[#E6E3DA] bg-[#FAF9F6] px-2.5 py-1 text-[13px] text-stone-700 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-200"
                        >
                          <span className="text-stone-500 dark:text-slate-400">{m.label}:</span>
                          <strong className="font-mono font-semibold tabular-nums">{m.value}</strong>
                        </span>
                      ))}
                    </div>

                    <button
                      type="button"
                      onClick={() => onOpenDoc(doc.id, false)}
                      className="inline-flex items-center gap-1 text-[14px] font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                    >
                      <span>站内双语阅读</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </article>
              ))}
            </div>
          </section>

          {/* 三大锁定高津贴岗位矩阵（业务选岗铁律） */}
          <section className="rounded-2xl border border-[#E4E1D8] bg-white p-6 sm:p-7 dark:border-slate-800 dark:bg-[#151B23]">
            <div className="border-b border-[#ECE9E0] pb-4 dark:border-slate-800">
              <h2 className="text-lg font-bold text-stone-900 dark:text-white">
                BME 三大锁定高津贴赛道矩阵（拒绝盲投低薪手工作坊）
              </h2>
              <p className="mt-0.5 text-[14px] text-stone-500 dark:text-slate-400">
                全面避开首年仅 682–850 € 的无协议小作坊，聚焦天然跨过 1,048 € 免自保金红线的医疗与医械核心方向
              </p>
            </div>

            <div className="mt-5 space-y-4">
              {TARGET_TRACK_MATRIX.map((row) => (
                <div
                  key={row.track}
                  className="rounded-xl border border-[#E8E5DC] bg-[#FAF9F6] p-5 dark:border-slate-800 dark:bg-[#10151C]"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="rounded-md bg-brand-700 px-2.5 py-0.5 text-[13px] font-semibold text-white whitespace-nowrap dark:bg-sky-600">
                        {row.priority}
                      </span>
                      <h3 className="text-[16px] font-bold text-stone-900 dark:text-white">{row.track}</h3>
                    </div>
                    <span className="font-mono text-[14.5px] font-bold text-emerald-800 tabular-nums whitespace-nowrap dark:text-emerald-400">
                      首年 {row.salaryRef}
                    </span>
                  </div>
                  <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13.5px] font-mono text-stone-600 dark:text-slate-400">
                    <span>目标岗位: {row.rolesDe}</span>
                    <span>·</span>
                    <span>薪资体系: {row.protocol}</span>
                  </div>
                  <p className="mt-2 text-[14.5px] leading-relaxed text-stone-700 dark:text-slate-300">
                    {row.rationale}
                  </p>
                </div>
              ))}
            </div>
          </section>
        </div>

        {/* 右栏 5/12 */}
        <div className="space-y-8 xl:col-span-5">
          {/* 全德实抓高梯度岗位精选（点击打开宽幅详情抽屉） */}
          <section className="rounded-2xl border border-[#E4E1D8] bg-white p-6 sm:p-7 dark:border-slate-800 dark:bg-[#151B23]">
            <div className="flex items-center justify-between gap-3 border-b border-[#ECE9E0] pb-4 dark:border-slate-800">
              <div>
                <h2 className="text-lg font-bold text-stone-900 dark:text-white">
                  全德高梯度岗位精选
                </h2>
                <p className="mt-0.5 text-[14px] text-stone-500 dark:text-slate-400">
                  点击任意岗位展开完整双语职责、薪资阶梯与德语原文
                </p>
              </div>
              <button
                type="button"
                onClick={() => onNavigate('jobs')}
                className="text-[14px] font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
              >
                全部 {activeCount} 条 →
              </button>
            </div>

            <div className="mt-4 divide-y divide-[#EFECE4] dark:divide-slate-800">
              {topJobs.map((job) => (
                <button
                  key={job.id}
                  type="button"
                  onClick={() => onSelectJob(job)}
                  className="group block w-full py-4 text-left transition first:pt-1 last:pb-1"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-md bg-brand-50 px-2 py-0.5 text-[13px] font-semibold text-brand-800 whitespace-nowrap dark:bg-sky-950/60 dark:text-sky-300">
                        {job.category}
                      </span>
                      <span className="text-[13px] font-medium text-stone-500 whitespace-nowrap dark:text-slate-400">
                        {job.institution_label}
                      </span>
                      {job.has_dorm && (
                        <span className="rounded-md bg-emerald-50 px-2 py-0.5 text-[13px] font-medium text-emerald-800 whitespace-nowrap dark:bg-emerald-950/50 dark:text-emerald-300">
                          提供宿舍
                        </span>
                      )}
                    </div>
                    <span className="font-mono text-[13.5px] font-bold text-stone-900 tabular-nums whitespace-nowrap dark:text-white">
                      {job.bme_match_score.toFixed(1)} 分
                    </span>
                  </div>

                  <div className="mt-1.5 text-[15.5px] font-bold text-stone-900 group-hover:text-brand-700 dark:text-slate-100 dark:group-hover:text-sky-400">
                    {job.title_zh}
                  </div>
                  <div className="mt-0.5 text-[14px] text-stone-600 dark:text-slate-300">
                    {job.employer_zh} · <span className="text-stone-500 dark:text-slate-400">{job.location_zh}</span>
                  </div>

                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[13.5px]">
                    <span className="font-mono font-semibold text-emerald-800 tabular-nums whitespace-nowrap dark:text-emerald-400">
                      {job.y1_brutto_eur ? `首年 ${job.y1_brutto_eur.toLocaleString()} €` : '薪资待核实'}
                      <span className="ml-1.5 font-sans font-normal text-stone-500 dark:text-slate-400">
                        ({job.salary_source_label})
                      </span>
                    </span>
                    <span className="inline-flex items-center gap-0.5 text-[13px] font-medium text-brand-700 opacity-80 group-hover:opacity-100 whitespace-nowrap dark:text-sky-400">
                      详情抽屉 <ArrowUpRight className="h-3.5 w-3.5" />
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </section>

          {/* 18 个月执行路线图 & 中长期远景档案入口 */}
          <section className="rounded-2xl border border-[#E4E1D8] bg-white p-6 sm:p-7 dark:border-slate-800 dark:bg-[#151B23]">
            <h2 className="text-lg font-bold text-stone-900 dark:text-white">
              18 个月备战里程碑与中长期档案
            </h2>
            <div className="mt-4 space-y-4">
              {EIGHTEEN_MONTH_MILESTONES.map((ms) => (
                <div key={ms.period} className="border-l-2 border-brand-600 pl-4 dark:border-sky-500">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[13px] font-bold text-brand-700 whitespace-nowrap dark:text-sky-400">
                      {ms.period}
                    </span>
                    <span className="text-[15px] font-bold text-stone-900 dark:text-slate-100">{ms.title}</span>
                  </div>
                  <p className="mt-1 text-[14px] leading-relaxed text-stone-600 dark:text-slate-300">
                    {ms.detail}
                  </p>
                </div>
              ))}
            </div>

            <div className="mt-6 rounded-xl border border-[#E8E5DC] bg-[#FAF9F6] p-4 space-y-2.5 dark:border-slate-800 dark:bg-[#10151C]">
              <div className="text-[14px] font-bold text-stone-900 dark:text-white">
                中长期政策监控扩展档案（已站内建档）
              </div>
              <div className="flex flex-col gap-2 text-[14px]">
                <button
                  type="button"
                  onClick={() => onOpenDoc('stag-10-einbuergerung', false)}
                  className="flex items-center justify-between text-left text-stone-700 hover:text-brand-700 dark:text-slate-300 dark:hover:text-sky-400"
                >
                  <span>• 德国 5 年常规入籍（3年§16a + 2年§18a）与 2 年特快永居</span>
                  <ArrowRight className="h-4 w-4 shrink-0" />
                </button>
                <button
                  type="button"
                  onClick={() => onOpenDoc('aufenthg-18a-familiennachzug', false)}
                  className="flex items-center justify-between text-left text-stone-700 hover:text-brand-700 dark:text-slate-300 dark:hover:text-sky-400"
                >
                  <span>• §18a 免 A1 配偶团聚红利 & 德国护照衔接新西兰绿名单</span>
                  <ArrowRight className="h-4 w-4 shrink-0" />
                </button>
              </div>
            </div>

            {/* Agent 静态接口地址栏 */}
            <div className="mt-5 flex items-center justify-between gap-2 rounded-xl border border-[#E8E5DC] bg-[#FAF9F6] px-3.5 py-2.5 text-[13px] text-stone-600 dark:border-slate-800 dark:bg-[#10151C] dark:text-slate-400">
              <span className="truncate font-mono">{exportUrls.llmsTxtUrl}</span>
              <button
                type="button"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(
                      exportUrls.isLocalhost ? exportUrls.githubPagesTemplateLlms : exportUrls.llmsTxtUrl
                    );
                    onToast('已复制全站 AI Agent 索引 llms.txt 链接');
                  } catch {
                    onToast('请手动复制链接');
                  }
                }}
                className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
              >
                <Copy className="h-3.5 w-3.5" />
                <span>复制 llms.txt</span>
              </button>
            </div>
          </section>
        </div>
      </div>
    </div>
  );
};
