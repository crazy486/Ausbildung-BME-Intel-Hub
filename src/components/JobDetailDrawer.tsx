import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Building2,
  Calendar,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  ExternalLink,
  HelpCircle,
  MapPin,
  Plus,
  Sparkles,
  X,
} from 'lucide-react';
import { JobDetailRecord, JobItem } from '../types/intel';

interface JobDetailDrawerProps {
  job: JobItem | null;
  detail: JobDetailRecord | null;
  loadingDetail: boolean;
  isTracked: boolean;
  redlineBruttoEur: number;
  onClose: () => void;
  onAddToCrm: (job: JobItem) => void;
  onOpenPromptModal: (job: JobItem, detail?: JobDetailRecord | null) => void;
  onQuickCopyPrompt: (job: JobItem, detail?: JobDetailRecord | null) => void;
  onToast: (msg: string) => void;
}

export const JobDetailDrawer: React.FC<JobDetailDrawerProps> = ({
  job,
  detail,
  loadingDetail,
  isTracked,
  redlineBruttoEur,
  onClose,
  onAddToCrm,
  onOpenPromptModal,
  onQuickCopyPrompt,
  onToast,
}) => {
  const [showGermanRaw, setShowGermanRaw] = useState<boolean>(false);

  useEffect(() => {
    setShowGermanRaw(false);
  }, [job?.id]);

  useEffect(() => {
    if (!job) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [job, onClose]);

  if (!job) return null;

  const isHighSafe = job.redline_status === 'high_safe';
  const isMarginal = job.redline_status === 'marginal_safe';
  const isBelow = job.redline_status === 'below_redline';

  const statusTone = isHighSafe
    ? 'border-emerald-200 bg-emerald-50/75 text-emerald-950 dark:border-emerald-800/70 dark:bg-emerald-950/35 dark:text-emerald-200'
    : isMarginal
      ? 'border-amber-200 bg-amber-50/80 text-amber-950 dark:border-amber-800/70 dark:bg-amber-950/35 dark:text-amber-200'
      : isBelow
        ? 'border-rose-300 bg-rose-50/85 text-rose-950 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-200'
        : 'border-stone-200 bg-[#FAF9F6] text-stone-800 dark:border-slate-700 dark:bg-slate-800/70 dark:text-slate-200';

  const sb = job.score_breakdown;

  return (
    <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-label="岗位完整双语详情">
      {/* 半透明遮罩 */}
      <div
        className="fixed inset-0 bg-stone-950/45 backdrop-blur-[2px] transition-opacity"
        onClick={onClose}
      />

      {/* 右侧宽幅阅读抽屉 */}
      <div className="relative z-10 flex h-full w-full max-w-3xl flex-col bg-white shadow-2xl dark:bg-[#141A22]">
        {/* 抽屉固定顶栏 */}
        <header className="flex items-start justify-between gap-4 border-b border-[#ECE9E0] px-6 py-5 sm:px-8 dark:border-slate-800">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-md bg-brand-700 px-2.5 py-0.5 text-[13px] font-semibold text-white whitespace-nowrap dark:bg-sky-600">
                {job.category}
              </span>
              <span className="rounded-md bg-stone-100 px-2.5 py-0.5 text-[13px] font-medium text-stone-700 whitespace-nowrap dark:bg-slate-800 dark:text-slate-300">
                {job.institution_label}
              </span>
              <span className="font-mono text-[13.5px] font-bold text-brand-800 tabular-nums whitespace-nowrap dark:text-sky-300">
                综合匹配 {job.bme_match_score.toFixed(1)} / 10
              </span>
              {job.status === 'expired' && (
                <span className="rounded-md bg-rose-100 px-2 py-0.5 text-[13px] font-semibold text-rose-800">
                  已下架归档
                </span>
              )}
            </div>

            <h2 className="text-xl font-bold leading-snug text-stone-900 sm:text-2xl dark:text-white">
              {job.title_zh}
            </h2>
            <p className="text-[15px] font-medium text-stone-600 dark:text-slate-300">{job.title_de}</p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-stone-200 p-2 text-stone-500 transition hover:bg-stone-100 hover:text-stone-900 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white"
            aria-label="关闭详情抽屉"
          >
            <X className="h-5 w-5" />
          </button>
        </header>

        {/* 抽屉可滚动主体 */}
        <div className="flex-1 overflow-y-auto px-6 py-6 sm:px-8 space-y-7 prose-editorial">
          {/* 1. 全字段德中双语机构与区位档案 */}
          <section className="rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] p-5 space-y-3 dark:border-slate-800 dark:bg-[#0F141B]">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-1">
                <div className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-stone-500 dark:text-slate-400">
                  <Building2 className="h-4 w-4 text-brand-700 dark:text-sky-400" />
                  雇主机构（中文 / 德语原名）
                </div>
                <div className="text-[15.5px] font-bold text-stone-900 dark:text-white">{job.employer_zh}</div>
                <div className="text-[14px] text-stone-600 dark:text-slate-300">{job.employer}</div>
              </div>

              <div className="space-y-1">
                <div className="inline-flex items-center gap-1.5 text-[13px] font-semibold text-stone-500 dark:text-slate-400">
                  <MapPin className="h-4 w-4 text-brand-700 dark:text-sky-400" />
                  地址与联邦州（含邮编）
                </div>
                <div className="text-[15.5px] font-bold text-stone-900 dark:text-white">{job.location_zh}</div>
                <div className="font-mono text-[14px] text-stone-600 dark:text-slate-300">{job.location_de}</div>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E6E3DA] pt-3 text-[13.5px] text-stone-600 dark:border-slate-800 dark:text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <Calendar className="h-4 w-4 text-stone-400" />
                开班时间：<strong className="text-stone-900 dark:text-slate-200">{detail?.intake_label_zh || job.start_date}</strong>
              </span>
              <span className="font-mono tabular-nums">
                BA 编号: {job.refnr} · 发布于 {job.published_at}
              </span>
            </div>
          </section>

          {/* 2. 薪资阶梯与 §16a 免自保金安全度深度拆解（实标 vs 协议参考严格分离） */}
          <section className={`rounded-xl border p-5 space-y-4 ${statusTone}`}>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                {isHighSafe ? (
                  <CheckCircle2 className="h-5 w-5 text-emerald-700 dark:text-emerald-400 shrink-0" />
                ) : isMarginal || isBelow ? (
                  <AlertTriangle className="h-5 w-5 text-amber-700 dark:text-amber-400 shrink-0" />
                ) : (
                  <HelpCircle className="h-5 w-5 text-stone-500 shrink-0" />
                )}
                <h3 className="text-[16.5px] font-bold">
                  薪资体系与 §16a 免自保金核定
                </h3>
              </div>

              <span
                className={`rounded-md px-2.5 py-1 text-[13px] font-bold whitespace-nowrap ${
                  job.salary_source === 'stated'
                    ? 'bg-emerald-800 text-white dark:bg-emerald-600'
                    : job.salary_source === 'tariff_reference'
                      ? 'bg-brand-700 text-white dark:bg-sky-600'
                      : 'bg-stone-700 text-white'
                }`}
              >
                {job.salary_source_label}
              </span>
            </div>

            {job.y1_brutto_eur ? (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="rounded-lg bg-white/85 p-3.5 border border-black/5 dark:bg-slate-900/80 dark:border-white/10">
                  <div className="text-[13px] opacity-75">第 1 学年税前 (1. Lehrjahr)</div>
                  <div className="mt-0.5 font-mono text-xl font-bold tabular-nums">
                    {job.y1_brutto_eur.toLocaleString()} €
                  </div>
                  <div className="mt-0.5 font-mono text-[13px] opacity-80 tabular-nums">
                    单身预估净额 ~{job.estimated_netto_eur?.toLocaleString()} €
                  </div>
                </div>

                <div className="rounded-lg bg-white/85 p-3.5 border border-black/5 dark:bg-slate-900/80 dark:border-white/10">
                  <div className="text-[13px] opacity-75">第 2 / 3 学年递增阶梯</div>
                  <div className="mt-0.5 font-mono text-[16.5px] font-bold tabular-nums">
                    {job.y2_brutto_eur ? `${job.y2_brutto_eur.toLocaleString()} €` : '按协议递增'}
                    {job.y3_brutto_eur ? ` → ${job.y3_brutto_eur.toLocaleString()} €` : ''}
                  </div>
                  <div className="mt-0.5 text-[13px] leading-snug opacity-85">{job.tariff_label}</div>
                </div>

                <div className="rounded-lg bg-white/85 p-3.5 border border-black/5 dark:bg-slate-900/80 dark:border-white/10">
                  <div className="text-[13px] opacity-75">较 {redlineBruttoEur.toLocaleString()}€ 免自保金线</div>
                  <div
                    className={`mt-0.5 font-mono text-xl font-bold tabular-nums ${
                      (job.redline_margin_eur ?? 0) >= 0
                        ? 'text-emerald-800 dark:text-emerald-400'
                        : 'text-rose-700 dark:text-rose-400'
                    }`}
                  >
                    {(job.redline_margin_eur ?? 0) >= 0
                      ? `+${job.redline_margin_eur} € / 月`
                      : `${job.redline_margin_eur} € / 月`}
                  </div>
                  <div className="mt-0.5 text-[13px] opacity-80">
                    {(job.redline_margin_eur ?? 0) >= 0 ? '免开冻结自保金账户' : '差额需补自保金预警'}
                  </div>
                </div>
              </div>
            ) : null}

            <p className="text-[14.5px] leading-relaxed">{job.stipend_safety_note}</p>

            {detail?.stated_evidence_de && (
              <div className="rounded-lg bg-white/75 px-3.5 py-2 font-mono text-[13px] opacity-90 dark:bg-slate-900/75">
                原文实标摘录：„{detail.stated_evidence_de}“
              </div>
            )}
          </section>

          {/* 3. 四维去通胀评分依据拆解 */}
          {sb && (
            <section className="rounded-xl border border-[#E6E3DA] bg-white p-5 dark:border-slate-800 dark:bg-[#10151C]">
              <div className="flex items-center justify-between">
                <h3 className="text-[15.5px] font-bold text-stone-900 dark:text-white">
                  BME 多维匹配评分明细（总分 {job.bme_match_score.toFixed(1)} / 10）
                </h3>
                <span className="text-[13px] text-stone-500 dark:text-slate-400">拒绝无效满分通胀</span>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4 text-[13.5px]">
                <div className="rounded-lg bg-[#FAF9F6] p-3 dark:bg-slate-800/70">
                  <div className="text-stone-500 dark:text-slate-400">专业课程契合</div>
                  <div className="mt-0.5 font-mono font-bold text-stone-900 tabular-nums dark:text-white">
                    {sb.track_fit.toFixed(1)} / 4.0
                  </div>
                </div>
                <div className="rounded-lg bg-[#FAF9F6] p-3 dark:bg-slate-800/70">
                  <div className="text-stone-500 dark:text-slate-400">机构层级权重</div>
                  <div className="mt-0.5 font-mono font-bold text-stone-900 tabular-nums dark:text-white">
                    {sb.employer_tier.toFixed(1)} / 2.5
                  </div>
                </div>
                <div className="rounded-lg bg-[#FAF9F6] p-3 dark:bg-slate-800/70">
                  <div className="text-stone-500 dark:text-slate-400">薪资确定与安全垫</div>
                  <div className="mt-0.5 font-mono font-bold text-stone-900 tabular-nums dark:text-white">
                    {sb.salary_certainty.toFixed(1)} / 2.0
                  </div>
                </div>
                <div className="rounded-lg bg-[#FAF9F6] p-3 dark:bg-slate-800/70">
                  <div className="text-stone-500 dark:text-slate-400">入学时间与宿舍福利</div>
                  <div className="mt-0.5 font-mono font-bold text-stone-900 tabular-nums dark:text-white">
                    {sb.intake_and_perks.toFixed(1)} / 1.3
                  </div>
                </div>
              </div>
            </section>
          )}

          {/* 4. 完整中文结构化岗位解析（培养职责 / 学历语言门槛 / 企业福利） */}
          {loadingDetail && !detail ? (
            <div className="py-10 text-center text-[15px] text-stone-500">正在加载分片详情与原始德语全文...</div>
          ) : (
            <div className="space-y-6">
              <section className="space-y-2.5">
                <h3 className="text-[17px] font-bold text-stone-900 dark:text-white">
                  一、 培养内容与核心临床 / 工程职责
                </h3>
                <ul className="space-y-2 text-[15.5px] leading-relaxed text-stone-700 dark:text-slate-200">
                  {(detail?.zh_duties ?? [job.zh_summary]).map((d, i) => (
                    <li key={i} className="flex items-start gap-2.5">
                      <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-700 dark:bg-sky-400" />
                      <span>{d}</span>
                    </li>
                  ))}
                </ul>
              </section>

              <section className="space-y-2.5">
                <h3 className="text-[17px] font-bold text-stone-900 dark:text-white">
                  二、 学历门槛、德语节点与合规要求
                </h3>
                <ul className="space-y-2 text-[15.5px] leading-relaxed text-stone-700 dark:text-slate-200">
                  {(detail?.zh_requirements ?? ['建议德语 B2（M10 考出 B1 后可先行网申）。']).map((r, i) => (
                    <li key={i} className="flex items-start gap-2.5">
                      <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-700 dark:bg-sky-400" />
                      <span>{r}</span>
                    </li>
                  ))}
                </ul>
              </section>

              <section className="space-y-2.5">
                <h3 className="text-[17px] font-bold text-stone-900 dark:text-white">
                  三、 企业福利与住宿交通支持
                </h3>
                <ul className="space-y-2 text-[15.5px] leading-relaxed text-stone-700 dark:text-slate-200">
                  {(detail?.zh_perks ?? ['享有德国法定带薪休假与双元制全套社保保障。']).map((p, i) => (
                    <li key={i} className="rounded-lg border border-[#ECE9E0] bg-[#FAF9F6] px-4 py-2.5 dark:border-slate-800 dark:bg-[#0F141B]">
                      {p}
                    </li>
                  ))}
                </ul>
              </section>

              {/* 5. 一键展开完整德语招工启事原文（一字不截断） */}
              <section className="rounded-xl border border-[#E4E1D8] overflow-hidden dark:border-slate-800">
                <div className="flex items-center justify-between bg-[#F5F3EE] px-5 py-3.5 dark:bg-slate-800/90">
                  <button
                    type="button"
                    onClick={() => setShowGermanRaw((v) => !v)}
                    className="flex flex-1 items-center justify-between text-left text-[15px] font-bold text-stone-900 dark:text-white"
                  >
                    <span>原始德语招工启事全文（Original-Stellenbeschreibung）</span>
                    <span className="inline-flex items-center gap-1 text-[13.5px] font-semibold text-brand-700 dark:text-sky-400">
                      {showGermanRaw ? (
                        <>
                          收起原文 <ChevronUp className="h-4 w-4" />
                        </>
                      ) : (
                        <>
                          展开完整德语全文 <ChevronDown className="h-4 w-4" />
                        </>
                      )}
                    </span>
                  </button>
                </div>

                {showGermanRaw && (
                  <div className="bg-[#FCFBF9] p-5 space-y-3 dark:bg-[#0D1219]">
                    <div className="flex justify-end">
                      <button
                        type="button"
                        onClick={async () => {
                          try {
                            await navigator.clipboard.writeText(detail?.full_description_de || '');
                            onToast('已复制完整德语招工启事原文');
                          } catch {
                            onToast('请手动选中复制');
                          }
                        }}
                        className="inline-flex items-center gap-1 text-[13px] font-semibold text-brand-700 hover:underline dark:text-sky-400"
                      >
                        <Copy className="h-3.5 w-3.5" />
                        <span>复制德语全文</span>
                      </button>
                    </div>
                    <pre className="whitespace-pre-wrap font-sans text-[15px] leading-relaxed text-stone-800 dark:text-slate-200">
                      {detail?.full_description_de || '暂无扩展正文，请点击下方联邦就业局直达链接查看雇主外部页面。'}
                    </pre>
                  </div>
                )}
              </section>
            </div>
          )}
        </div>

        {/* 抽屉固定底栏：单行清爽排布 */}
        <footer className="flex flex-wrap items-center justify-between gap-2.5 border-t border-[#ECE9E0] bg-[#FAF9F6] px-6 py-4 sm:px-8 dark:border-slate-800 dark:bg-[#10151C]">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => onAddToCrm(job)}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-[14px] font-semibold transition whitespace-nowrap ${
                isTracked
                  ? 'bg-emerald-100 text-emerald-900 hover:bg-emerald-200 dark:bg-emerald-950/70 dark:text-emerald-300'
                  : 'bg-brand-700 text-white hover:bg-brand-800 dark:bg-sky-600 dark:hover:bg-sky-500'
              }`}
            >
              {isTracked ? (
                <>
                  <Check className="h-4 w-4" />
                  <span>已追踪</span>
                </>
              ) : (
                <>
                  <Plus className="h-4 w-4" />
                  <span>加入追踪</span>
                </>
              )}
            </button>

            <button
              type="button"
              onClick={() => onQuickCopyPrompt(job, detail)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[14px] font-semibold text-stone-800 transition hover:bg-stone-100 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              <Sparkles className="h-4 w-4 text-brand-700 dark:text-sky-400" />
              <span>复制文书 Prompt</span>
            </button>

            <button
              type="button"
              onClick={() => onOpenPromptModal(job, detail)}
              className="rounded-xl px-2 py-2 text-[13.5px] font-medium text-stone-600 hover:text-stone-900 hover:underline whitespace-nowrap dark:text-slate-400 dark:hover:text-white"
            >
              4种模板
            </button>
          </div>

          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-[14px] font-bold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
          >
            <span>官方招工源直投</span>
            <ExternalLink className="h-4 w-4" />
          </a>
        </footer>
      </div>
    </div>
  );
};
