import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  Building2,
  Calendar,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  Filter,
  MapPin,
  Plus,
  Search,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react';
import { JobCategory, JobItem, JobsPayload } from '../types/intel';

interface JobRadarViewProps {
  jobsData: JobsPayload | null;
  trackedJobIds: Set<string>;
  onAddToCrm: (job: JobItem) => void;
  onQuickCopyPrompt: (job: JobItem) => void;
  onOpenPromptModal: (job: JobItem) => void;
  onGoToCrm: () => void;
}

const CATEGORIES: ('全部' | JobCategory)[] = ['全部', 'MTR', 'MTL', 'OTA-ATA', '医械工业', '护理', '其他'];

export const JobRadarView: React.FC<JobRadarViewProps> = ({
  jobsData,
  trackedJobIds,
  onAddToCrm,
  onQuickCopyPrompt,
  onOpenPromptModal,
  onGoToCrm,
}) => {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<'全部' | JobCategory>('全部');
  const [selectedState, setSelectedState] = useState<string>('全部');
  const [minScore, setMinScore] = useState<number>(0);
  const [originFilter, setOriginFilter] = useState<'all' | 'live' | 'sample'>('all');
  const [onlyPublicOrMajor, setOnlyPublicOrMajor] = useState(false);
  const [onlySafeStipend, setOnlySafeStipend] = useState(false);

  const jobs = jobsData?.jobs ?? [];

  const allStates = useMemo(() => {
    const s = new Set<string>();
    jobs.forEach((j) => {
      if (j.state) s.add(j.state);
    });
    return ['全部', ...Array.from(s).sort()];
  }, [jobs]);

  const filteredJobs = useMemo(() => {
    const q = search.trim().toLowerCase();
    return jobs.filter((job) => {
      if (category !== '全部' && job.category !== category) return false;
      if (selectedState !== '全部' && job.state !== selectedState) return false;
      if (job.bme_match_score < minScore) return false;
      if (originFilter !== 'all' && job.data_origin !== originFilter) return false;
      if (onlyPublicOrMajor && !job.is_public_or_major) return false;
      if (onlySafeStipend && job.stipend_status === 'risk') return false;
      if (!q) return true;
      const haystack = `${job.title_de} ${job.title_zh} ${job.employer} ${job.employer_zh ?? ''} ${job.city} ${job.state} ${job.zh_summary} ${job.stipend_safety_note}`.toLowerCase();
      return haystack.includes(q);
    });
  }, [jobs, search, category, selectedState, minScore, originFilter, onlyPublicOrMajor, onlySafeStipend]);

  return (
    <div className="space-y-4">
      {/* 数据源说明横幅（清晰区分实抓数据与内置示例数据） */}
      <div className="flex flex-col justify-between gap-2 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-xs sm:flex-row sm:items-center">
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1 rounded-md bg-slate-900 px-2 py-0.5 text-[11px] font-semibold text-white">
            数据源透明度标识
          </span>
          <span className="text-slate-600">{jobsData?.meta.data_mode_label ?? '岗位情报加载完毕'}</span>
        </div>
        <div className="flex items-center gap-3 text-[11px] text-slate-500">
          <span className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            BA 实抓: <strong className="font-mono text-slate-900">{jobsData?.meta.live_count ?? 0}</strong>
          </span>
          <span className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full bg-sky-500" />
            示例基准: <strong className="font-mono text-slate-900">{jobsData?.meta.sample_count ?? 0}</strong>
          </span>
        </div>
      </div>

      {/* 多维筛选器面板 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
        <div className="flex flex-col justify-between gap-3 lg:flex-row lg:items-center">
          {/* 类别切换 */}
          <div className="flex flex-wrap items-center gap-1.5">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                  category === cat
                    ? 'bg-slate-900 text-white'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          {/* 关键词搜索 */}
          <div className="relative w-full lg:w-72">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="搜岗位/雇主/城市：Charité / MRT / Jena..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 py-1.5 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-slate-900 focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        {/* 二级精细筛选行 */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3 text-xs">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="inline-flex items-center gap-1 text-slate-500">
              <Filter className="h-3.5 w-3.5" />
              筛选:
            </span>

            <select
              aria-label="按德国联邦州筛选"
              value={selectedState}
              onChange={(e) => setSelectedState(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-700 focus:border-slate-900 focus:outline-none"
            >
              {allStates.map((st) => (
                <option key={st} value={st}>
                  {st === '全部' ? '全部联邦州' : st}
                </option>
              ))}
            </select>

            <select
              aria-label="按最低 BME 匹配度评分筛选"
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-700 focus:border-slate-900 focus:outline-none"
            >
              <option value={0}>全部匹配度 (1-10分)</option>
              <option value={7}>≥ 7 分 (对口推荐)</option>
              <option value={8}>≥ 8 分 (高度匹配)</option>
              <option value={9}>≥ 9 分 (BME 黄金岗位)</option>
            </select>

            <select
              aria-label="按数据来源筛选"
              value={originFilter}
              onChange={(e) => setOriginFilter(e.target.value as 'all' | 'live' | 'sample')}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-700 focus:border-slate-900 focus:outline-none"
            >
              <option value="all">全部来源 (实抓 + 示例)</option>
              <option value="live">仅看 BA 官方实抓</option>
              <option value="sample">仅看内置示例基准</option>
            </select>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <label className="inline-flex cursor-pointer items-center gap-1.5 text-slate-700 select-none">
              <input
                type="checkbox"
                checked={onlyPublicOrMajor}
                onChange={(e) => setOnlyPublicOrMajor(e.target.checked)}
                className="rounded border-slate-300 text-slate-900 focus:ring-slate-900"
              />
              <span>仅看大学医院/医械大厂</span>
            </label>

            <label className="inline-flex cursor-pointer items-center gap-1.5 text-slate-700 select-none">
              <input
                type="checkbox"
                checked={onlySafeStipend}
                onChange={(e) => setOnlySafeStipend(e.target.checked)}
                className="rounded border-slate-300 text-slate-900 focus:ring-slate-900"
              />
              <span>剔除低于 1,048€ 红线预警岗</span>
            </label>

            <span className="font-mono text-[11px] text-slate-400 tabular-nums">
              显示 {filteredJobs.length} / {jobs.length}
            </span>
          </div>
        </div>
      </div>

      {/* 岗位卡片网格 */}
      {filteredJobs.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
          当前筛选条件下暂无岗位。若选择了「仅看 BA 官方实抓」且尚未运行后台抓取，请先切换为「全部来源」或执行{' '}
          <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono">python3 scripts/run_pipeline.py</code>。
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {filteredJobs.map((job) => {
            const isTracked = trackedJobIds.has(job.id);
            const isRisk = job.stipend_status === 'risk';
            const isVerify = job.stipend_status === 'verify';

            return (
              <article
                key={job.id}
                className={`flex flex-col justify-between rounded-2xl border bg-white transition hover:shadow-sm ${
                  isRisk ? 'border-rose-300 bg-rose-50/20' : 'border-slate-200 hover:border-slate-300'
                } p-4`}
              >
                <div>
                  {/* 卡片顶栏：匹配分 + 类别 + 公立/名企 + 示例/实抓标签 */}
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`rounded-md px-2 py-0.5 font-mono text-xs font-bold tabular-nums ${
                          job.bme_match_score >= 9
                            ? 'bg-slate-900 text-white'
                            : job.bme_match_score >= 7
                              ? 'bg-slate-700 text-white'
                              : 'bg-slate-200 text-slate-700'
                        }`}
                      >
                        BME 匹配 {job.bme_match_score}/10
                      </span>

                      <span className="rounded-md bg-sky-50 px-2 py-0.5 text-xs font-semibold text-sky-800">
                        {job.category}
                      </span>

                      {job.is_public_or_major && (
                        <span className="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-800">
                          公立医院 / 知名医械
                        </span>
                      )}
                    </div>

                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[10px] font-semibold ${
                        job.data_origin === 'live'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                      title={job.data_origin === 'live' ? '来自德国联邦就业局 Jobsuche API 实时采集' : '内置高保真基准示例数据'}
                    >
                      {job.data_origin === 'live' ? '🟢 实抓数据 (BA API)' : '📘 示例数据 (Sample)'}
                    </span>
                  </div>

                  {/* 德语原名 + 中文岗位释义 */}
                  <h3 className="mt-2.5 text-sm font-bold leading-snug text-slate-900">{job.title_de}</h3>
                  <div className="mt-0.5 text-xs font-medium text-slate-600">{job.title_zh}</div>

                  {/* 雇主、城市、开课时间 */}
                  <div className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600">
                    <span className="inline-flex items-center gap-1 font-semibold text-slate-800">
                      <Building2 className="h-3.5 w-3.5 text-slate-400" />
                      {job.employer}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5 text-slate-400" />
                      {job.city} · {job.state}
                    </span>
                    <span className="inline-flex items-center gap-1 font-mono text-[11px] tabular-nums">
                      <Calendar className="h-3.5 w-3.5 text-slate-400" />
                      开班: {job.start_date}
                    </span>
                  </div>

                  {/* 中文核心摘要 */}
                  <p className="mt-2.5 text-xs leading-relaxed text-slate-700">{job.zh_summary}</p>

                  {/* §16a 免自保金薪资安全评估条 */}
                  <div
                    className={`mt-3 rounded-xl border p-2.5 text-[11px] leading-relaxed ${
                      isRisk
                        ? 'border-rose-200 bg-rose-50 text-rose-900'
                        : isVerify
                          ? 'border-amber-200 bg-amber-50/70 text-amber-900'
                          : 'border-emerald-200 bg-emerald-50/60 text-emerald-950'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 font-semibold">
                      <span className="inline-flex items-center gap-1">
                        {isRisk ? (
                          <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
                        ) : (
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                        )}
                        §16a 免自保金风控评估
                      </span>
                      {job.estimated_brutto_eur && (
                        <span className="font-mono tabular-nums">
                          预估首年: ~{job.estimated_brutto_eur.toLocaleString()} € 税前/月
                        </span>
                      )}
                    </div>
                    <p className="mt-1">{job.stipend_safety_note}</p>
                  </div>
                </div>

                {/* 底部操作栏：CRM 追踪 + 一键复制 Gemini Prompt + 直达链接 */}
                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                  <div className="flex flex-wrap items-center gap-1.5">
                    {isTracked ? (
                      <button
                        type="button"
                        onClick={onGoToCrm}
                        className="inline-flex items-center gap-1 rounded-lg border border-emerald-300 bg-emerald-50 px-2.5 py-1.5 text-xs font-semibold text-emerald-800 hover:bg-emerald-100"
                      >
                        <Check className="h-3.5 w-3.5" />
                        <span>已追踪 · 查看进度</span>
                      </button>
                    ) : (
                      <button
                        type="button"
                        onClick={() => onAddToCrm(job)}
                        className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                      >
                        <Plus className="h-3.5 w-3.5" />
                        <span>加入投递追踪</span>
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={() => onQuickCopyPrompt(job)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
                      title="一键复制「我的生医工背景 + 岗位德语详情 + 定制德语 Anschreiben / 模拟面试指令」到剪贴板"
                    >
                      <Sparkles className="h-3.5 w-3.5 text-sky-600" />
                      <Copy className="h-3 w-3 text-slate-400" />
                      <span>复制动机信/面试 Prompt</span>
                    </button>

                    <button
                      type="button"
                      onClick={() => onOpenPromptModal(job)}
                      className="inline-flex items-center rounded-lg border border-slate-200 bg-slate-50 p-1.5 text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                      title="打开 Prompt 定制弹窗（切换纯动机信 / 面试模拟 / HR 问询邮件）"
                    >
                      <SlidersHorizontal className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <a
                    href={job.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 hover:text-sky-900"
                  >
                    <span>官方岗位页</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
};
