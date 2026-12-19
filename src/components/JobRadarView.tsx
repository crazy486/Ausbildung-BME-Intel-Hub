import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  ArrowUpRight,
  Building2,
  Calendar,
  Check,
  CheckCircle2,
  HelpCircle,
  Home,
  MapPin,
  Plus,
  Search,
  Sparkles,
} from 'lucide-react';
import { JobCategory, JobItem, JobsPayload } from '../types/intel';

interface JobRadarViewProps {
  jobsData: JobsPayload | null;
  trackedJobIds: Set<string>;
  onSelectJob: (job: JobItem) => void;
  onAddToCrm: (job: JobItem) => void;
  onQuickCopyPrompt: (job: JobItem) => void;
  onOpenCrm: () => void;
}

const TRACK_TABS: { id: '全部' | JobCategory; label: string }[] = [
  { id: '全部', label: '全部赛道' },
  { id: 'MTR', label: 'MTR 放射影像' },
  { id: 'MTL', label: 'MTL 医学检验' },
  { id: 'OTA-ATA', label: 'OTA / ATA 手术麻醉' },
  { id: '医械工业', label: '医械机电与电子' },
  { id: '护理', label: '大学医院护理' },
];

type SortMode = 'score' | 'salary_desc' | 'newest';
type SalaryFilter = 'all' | 'stated_only' | 'high_safe' | 'exclude_below';
type TierFilter = 'all' | 'uniklinik' | 'public_all' | 'medtech_all';

const PAGE_STEP = 24;

export const JobRadarView: React.FC<JobRadarViewProps> = ({
  jobsData,
  trackedJobIds,
  onSelectJob,
  onAddToCrm,
  onQuickCopyPrompt,
  onOpenCrm,
}) => {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<'全部' | JobCategory>('全部');
  const [selectedState, setSelectedState] = useState<string>('全部');
  const [salaryFilter, setSalaryFilter] = useState<SalaryFilter>('all');
  const [tierFilter, setTierFilter] = useState<TierFilter>('all');
  const [onlyDorm, setOnlyDorm] = useState<boolean>(false);
  const [onlyNew7d, setOnlyNew7d] = useState<boolean>(false);
  const [showExpired, setShowExpired] = useState<boolean>(false);
  const [sortMode, setSortMode] = useState<SortMode>('score');
  const [visibleCount, setVisibleCount] = useState<number>(PAGE_STEP);

  const allJobs = jobsData?.jobs ?? [];
  const activeJobs = useMemo(() => allJobs.filter((j) => j.status !== 'expired'), [allJobs]);
  const expiredCount = jobsData?.meta.expired_count ?? allJobs.length - activeJobs.length;

  const stateOptions = useMemo(() => {
    const map = new Map<string, { zh: string; count: number }>();
    activeJobs.forEach((j) => {
      if (!j.state || j.state === 'Deutschland') return;
      const cur = map.get(j.state);
      map.set(j.state, {
        zh: j.state_zh || j.state,
        count: (cur?.count ?? 0) + 1,
      });
    });
    return Array.from(map.entries()).sort((a, b) => b[1].count - a[1].count);
  }, [activeJobs]);

  const categoryCounts = useMemo(() => {
    const counts: Record<string, number> = { 全部: activeJobs.length };
    activeJobs.forEach((j) => {
      counts[j.category] = (counts[j.category] || 0) + 1;
    });
    return counts;
  }, [activeJobs]);

  const filteredJobs = useMemo(() => {
    const q = search.trim().toLowerCase();
    const basePool = showExpired ? allJobs : activeJobs;

    const matched = basePool.filter((job) => {
      if (category !== '全部' && job.category !== category) return false;
      if (selectedState !== '全部' && job.state !== selectedState) return false;
      if (onlyDorm && !job.has_dorm) return false;
      if (onlyNew7d && !job.is_new_7d) return false;

      if (salaryFilter === 'stated_only' && job.salary_source !== 'stated') return false;
      if (salaryFilter === 'high_safe' && job.redline_status !== 'high_safe') return false;
      if (salaryFilter === 'exclude_below' && job.redline_status === 'below_redline') return false;

      if (tierFilter === 'uniklinik' && job.institution_type !== 'uniklinik') return false;
      if (
        tierFilter === 'public_all' &&
        !['uniklinik', 'public_hospital', 'group_or_church_hospital'].includes(job.institution_type)
      ) {
        return false;
      }
      if (
        tierFilter === 'medtech_all' &&
        !['medtech_giant', 'medtech_sme'].includes(job.institution_type)
      ) {
        return false;
      }

      if (!q) return true;
      const haystack = [
        job.title_de,
        job.title_zh,
        job.employer,
        job.employer_zh,
        job.location_de,
        job.location_zh,
        job.tariff_label,
        job.zh_summary,
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });

    const sorted = [...matched];
    if (sortMode === 'salary_desc') {
      sorted.sort((a, b) => (b.y1_brutto_eur ?? -1) - (a.y1_brutto_eur ?? -1));
    } else if (sortMode === 'newest') {
      sorted.sort((a, b) => b.published_at.localeCompare(a.published_at));
    } else {
      sorted.sort((a, b) => b.bme_match_score - a.bme_match_score);
    }
    return sorted;
  }, [
    allJobs,
    activeJobs,
    showExpired,
    category,
    selectedState,
    onlyDorm,
    onlyNew7d,
    salaryFilter,
    tierFilter,
    search,
    sortMode,
  ]);

  const displayedJobs = filteredJobs.slice(0, visibleCount);
  const redlineEur = jobsData?.meta.redline_brutto_eur ?? 1048;

  const resetPagination = () => setVisibleCount(PAGE_STEP);

  return (
    <div className="space-y-6">
      {/* 1. 全德岗位池完整度与核心行情遥测带（彻底摒弃假数据） */}
      <section className="rounded-2xl border border-[#E4E1D8] bg-white p-6 dark:border-slate-800 dark:bg-[#151B23]">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-xl font-bold text-stone-900 dark:text-white">
                全德 BME 双元制岗位雷达（BA Jobsuche 全分页直连）
              </h1>
              <span className="rounded-md bg-emerald-50 px-2.5 py-0.5 text-[13px] font-semibold text-emerald-800 whitespace-nowrap dark:bg-emerald-950/60 dark:text-emerald-300">
                100% 真实在招 · 0 示例假数据
              </span>
            </div>
            <p className="mt-1 text-[14.5px] text-stone-600 dark:text-slate-300">
              所有岗位均拉取了联邦就业局单岗详情全文并做德中双语结构化拆解；点击任意卡片打开右侧宽幅抽屉阅读完整培养职责与德语原文
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <div className="rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] px-4 py-2.5 text-center dark:border-slate-700 dark:bg-slate-800/70">
              <div className="text-[12.5px] text-stone-500 whitespace-nowrap dark:text-slate-400">全德有效岗位</div>
              <div className="font-mono text-lg font-bold text-stone-900 tabular-nums whitespace-nowrap dark:text-white">
                {jobsData?.meta.active_count ?? activeJobs.length}
              </div>
            </div>
            <div className="rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] px-4 py-2.5 text-center dark:border-slate-700 dark:bg-slate-800/70">
              <div className="text-[12.5px] text-stone-500 whitespace-nowrap dark:text-slate-400">近 7 日新增</div>
              <div className="font-mono text-lg font-bold text-emerald-700 tabular-nums whitespace-nowrap dark:text-emerald-400">
                +{jobsData?.meta.new_last_7d_count ?? 0}
              </div>
            </div>
            <div className="rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] px-4 py-2.5 text-center dark:border-slate-700 dark:bg-slate-800/70">
              <div className="text-[12.5px] text-stone-500 whitespace-nowrap dark:text-slate-400">原文实标津贴</div>
              <div className="font-mono text-lg font-bold text-brand-700 tabular-nums whitespace-nowrap dark:text-sky-400">
                {jobsData?.meta.stated_salary_count ?? 0}
              </div>
            </div>
            <div className="rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] px-4 py-2.5 text-center dark:border-slate-700 dark:bg-slate-800/70">
              <div className="text-[12.5px] text-stone-500 whitespace-nowrap dark:text-slate-400">提供员工宿舍</div>
              <div className="font-mono text-lg font-bold text-stone-900 tabular-nums whitespace-nowrap dark:text-white">
                {jobsData?.meta.dorm_count ?? 0}
              </div>
            </div>
          </div>
        </div>

        {/* 2. 清爽水平赛道 Tab 栏（独立通栏单行铺开） + 搜索与精细过滤控制行 */}
        <div className="mt-6 space-y-4 border-t border-[#ECE9E0] pt-5 dark:border-slate-800">
          <div className="flex flex-wrap items-center gap-2">
            {TRACK_TABS.map((t) => {
              const active = category === t.id;
              const cnt = categoryCounts[t.id] ?? 0;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => {
                    setCategory(t.id);
                    resetPagination();
                  }}
                  className={`rounded-xl px-3.5 py-2 text-[14px] font-medium transition whitespace-nowrap ${
                    active
                      ? 'bg-brand-700 text-white shadow-sm dark:bg-sky-600'
                      : 'bg-[#F5F3EE] text-stone-700 hover:bg-stone-200/70 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'
                  }`}
                >
                  {t.label}
                  <span className="ml-1.5 font-mono text-[13px] opacity-85 tabular-nums">({cnt})</span>
                </button>
              );
            })}
          </div>

          {/* 二级检索与精细过滤控制行 */}
          <div className="flex flex-wrap items-center justify-between gap-3 pt-1 text-[14px]">
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="relative w-full sm:w-64">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-400" />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    resetPagination();
                  }}
                  placeholder="搜岗位 / 雇主 / 城市 / 邮编..."
                  className="w-full rounded-xl border border-[#D8D4C8] bg-[#FAF9F6] py-1.5 pl-9 pr-3 text-[14px] text-stone-900 placeholder:text-stone-400 focus:border-brand-700 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>
              <select
                aria-label="按联邦州筛选"
                value={selectedState}
                onChange={(e) => {
                  setSelectedState(e.target.value);
                  resetPagination();
                }}
                className="rounded-xl border border-[#D8D4C8] bg-white px-3 py-1.5 text-[14px] text-stone-800 focus:border-brand-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="全部">全部德国联邦州</option>
                {stateOptions.map(([stDe, info]) => (
                  <option key={stDe} value={stDe}>
                    {info.zh} · {stDe} ({info.count})
                  </option>
                ))}
              </select>

              <select
                aria-label="按薪资来源与免自保金安全度筛选"
                value={salaryFilter}
                onChange={(e) => {
                  setSalaryFilter(e.target.value as SalaryFilter);
                  resetPagination();
                }}
                className="rounded-xl border border-[#D8D4C8] bg-white px-3 py-1.5 text-[14px] text-stone-800 focus:border-brand-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="all">全部薪资来源状态</option>
                <option value="stated_only">仅看招工原文实标津贴</option>
                <option value="high_safe">高薪安全 (≥ 1,180 € 税前)</option>
                <option value="exclude_below">剔除低于 {redlineEur}€ 预警岗</option>
              </select>

              <select
                aria-label="按雇主机构层级筛选"
                value={tierFilter}
                onChange={(e) => {
                  setTierFilter(e.target.value as TierFilter);
                  resetPagination();
                }}
                className="rounded-xl border border-[#D8D4C8] bg-white px-3 py-1.5 text-[14px] text-stone-800 focus:border-brand-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="all">全部雇主机构属性</option>
                <option value="uniklinik">仅看大学附属医院 (Uniklinik)</option>
                <option value="public_all">公立 / 大学 / 大型综合医院</option>
                <option value="medtech_all">医疗器械与实验室科技企业</option>
              </select>

              <select
                aria-label="排序方式"
                value={sortMode}
                onChange={(e) => setSortMode(e.target.value as SortMode)}
                className="rounded-xl border border-[#D8D4C8] bg-white px-3 py-1.5 text-[14px] text-stone-800 focus:border-brand-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="score">按 BME 综合匹配分排序</option>
                <option value="salary_desc">按首年税前津贴从高到低</option>
                <option value="newest">按最新发布时间排序</option>
              </select>
            </div>

            <div className="flex flex-wrap items-center gap-4">
              <label className="inline-flex cursor-pointer items-center gap-1.5 text-stone-700 select-none whitespace-nowrap dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={onlyDorm}
                  onChange={(e) => {
                    setOnlyDorm(e.target.checked);
                    resetPagination();
                  }}
                  className="h-4 w-4 rounded border-stone-300 text-brand-700 focus:ring-brand-700"
                />
                <span>仅看提供员工宿舍</span>
              </label>

              <label className="inline-flex cursor-pointer items-center gap-1.5 text-stone-700 select-none whitespace-nowrap dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={onlyNew7d}
                  onChange={(e) => {
                    setOnlyNew7d(e.target.checked);
                    resetPagination();
                  }}
                  className="h-4 w-4 rounded border-stone-300 text-brand-700 focus:ring-brand-700"
                />
                <span>近 7 日新增</span>
              </label>

              {expiredCount > 0 && (
                <label className="inline-flex cursor-pointer items-center gap-1.5 text-stone-500 select-none whitespace-nowrap dark:text-slate-400">
                  <input
                    type="checkbox"
                    checked={showExpired}
                    onChange={(e) => setShowExpired(e.target.checked)}
                    className="h-4 w-4 rounded border-stone-300 text-brand-700"
                  />
                  <span>含近期下架 ({expiredCount})</span>
                </label>
              )}

              <span className="font-mono text-[13.5px] text-stone-500 tabular-nums whitespace-nowrap dark:text-slate-400">
                匹配 {filteredJobs.length} 条
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* 3. 宽敞双列岗位卡片网格（p-6 大留白，每卡 ≤ 3 徽标，渐进式披露） */}
      {displayedJobs.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-[#D8D4C8] bg-white p-14 text-center text-[15.5px] text-stone-500 dark:border-slate-700 dark:bg-[#151B23] dark:text-slate-400">
          当前筛选组合下暂无匹配岗位，建议放宽联邦州或薪资来源筛选条件。
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            {displayedJobs.map((job) => {
              const isTracked = trackedJobIds.has(job.id);
              const isBelow = job.redline_status === 'below_redline';
              const isHighSafe = job.redline_status === 'high_safe';
              const isMarginal = job.redline_status === 'marginal_safe';

              return (
                <article
                  key={job.id}
                  onClick={() => onSelectJob(job)}
                  className={`group flex cursor-pointer flex-col justify-between rounded-2xl border bg-white p-6 transition hover:shadow-md dark:bg-[#151B23] ${
                    isBelow
                      ? 'border-rose-300 dark:border-rose-800/80'
                      : 'border-[#E4E1D8] hover:border-brand-600/60 dark:border-slate-800 dark:hover:border-sky-500/60'
                  }`}
                >
                  <div className="space-y-4">
                    {/* 卡片顶栏：严格控制不超过 3 个高价值标签 + 右侧梯度评分 */}
                    <div className="flex items-center justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-md bg-brand-50 px-2.5 py-0.5 text-[13px] font-semibold text-brand-800 whitespace-nowrap dark:bg-sky-950/70 dark:text-sky-300">
                          {job.category} · {job.institution_label}
                        </span>
                        {job.has_dorm ? (
                          <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2.5 py-0.5 text-[13px] font-semibold text-emerald-800 whitespace-nowrap dark:bg-emerald-950/60 dark:text-emerald-300">
                            <Home className="h-3.5 w-3.5" />
                            提供宿舍
                          </span>
                        ) : job.is_new_7d ? (
                          <span className="rounded-md bg-amber-50 px-2.5 py-0.5 text-[13px] font-semibold text-amber-900 whitespace-nowrap dark:bg-amber-950/60 dark:text-amber-300">
                            近 7 日新增
                          </span>
                        ) : null}
                      </div>

                      <span
                        className={`rounded-lg px-2.5 py-1 font-mono text-[13.5px] font-bold tabular-nums whitespace-nowrap ${
                          job.bme_match_score >= 8.8
                            ? 'bg-stone-900 text-white dark:bg-sky-500 dark:text-slate-950'
                            : job.bme_match_score >= 7.5
                              ? 'bg-stone-100 text-stone-900 dark:bg-slate-800 dark:text-white'
                              : 'bg-stone-100 text-stone-600 dark:bg-slate-800/70 dark:text-slate-300'
                        }`}
                      >
                        匹配 {job.bme_match_score.toFixed(1)}
                      </span>
                    </div>

                    {/* 岗位双语全称（无硬截断） */}
                    <div>
                      <h2 className="text-[18px] font-bold leading-snug text-stone-900 group-hover:text-brand-700 dark:text-white dark:group-hover:text-sky-400">
                        {job.title_zh}
                      </h2>
                      <p className="mt-1 text-[14.5px] leading-snug text-stone-600 dark:text-slate-300">
                        {job.title_de}
                      </p>
                    </div>

                    {/* 雇主双语名称 & 清洗后双语城市联邦州邮编 */}
                    <div className="space-y-1.5 text-[14.5px] text-stone-700 dark:text-slate-300">
                      <div className="flex items-start gap-2">
                        <Building2 className="mt-1 h-4 w-4 shrink-0 text-stone-400" />
                        <div>
                          <span className="font-semibold text-stone-900 dark:text-slate-100">
                            {job.employer_zh}
                          </span>
                          <span className="ml-1.5 text-[13.5px] text-stone-500 dark:text-slate-400">
                            ({job.employer})
                          </span>
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 text-[14px] text-stone-600 dark:text-slate-400">
                        <span className="inline-flex items-center gap-2">
                          <MapPin className="h-4 w-4 shrink-0 text-stone-400" />
                          <span>
                            <strong className="font-medium text-stone-800 dark:text-slate-200">
                              {job.location_zh}
                            </strong>{' '}
                            · <span className="font-mono text-[13.5px]">{job.location_de}</span>
                          </span>
                        </span>

                        <span className="inline-flex items-center gap-1.5 font-mono text-[13.5px] tabular-nums whitespace-nowrap">
                          <Calendar className="h-3.5 w-3.5 text-stone-400" />
                          开班 {job.start_date}
                        </span>
                      </div>
                    </div>

                    {/* 强化版薪资来源区分与 §16a 免自保金安全度指示器 */}
                    <div
                      className={`rounded-xl border px-4 py-3.5 ${
                        isHighSafe
                          ? 'border-emerald-200/80 bg-emerald-50/55 dark:border-emerald-900/60 dark:bg-emerald-950/25'
                          : isMarginal
                            ? 'border-amber-200 bg-amber-50/60 dark:border-amber-900/60 dark:bg-amber-950/25'
                            : isBelow
                              ? 'border-rose-300 bg-rose-50/75 dark:border-rose-800 dark:bg-rose-950/35'
                              : 'border-[#E8E5DC] bg-[#FAF9F6] dark:border-slate-800 dark:bg-[#10151C]'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          {isHighSafe ? (
                            <CheckCircle2 className="h-4 w-4 text-emerald-700 dark:text-emerald-400 shrink-0" />
                          ) : isMarginal || isBelow ? (
                            <AlertTriangle className="h-4 w-4 text-amber-700 dark:text-amber-400 shrink-0" />
                          ) : (
                            <HelpCircle className="h-4 w-4 text-stone-400 shrink-0" />
                          )}
                          <span className="text-[13px] font-bold text-stone-700 whitespace-nowrap dark:text-slate-200">
                            {job.salary_source_label}
                          </span>
                        </div>

                        {job.y1_brutto_eur ? (
                          <div className="flex items-baseline gap-2 font-mono tabular-nums whitespace-nowrap">
                            <span className="text-[16px] font-bold text-stone-900 dark:text-white">
                              首年 {job.y1_brutto_eur.toLocaleString()} €
                            </span>
                            <span
                              className={`text-[13px] font-semibold ${
                                (job.redline_margin_eur ?? 0) >= 0
                                  ? 'text-emerald-800 dark:text-emerald-400'
                                  : 'text-rose-700 dark:text-rose-400'
                              }`}
                            >
                              ({(job.redline_margin_eur ?? 0) >= 0 ? `+${job.redline_margin_eur}` : job.redline_margin_eur}€ vs 红线)
                            </span>
                          </div>
                        ) : (
                          <span className="text-[13.5px] font-medium text-stone-500 whitespace-nowrap dark:text-slate-400">
                            未标具体金额 · 需面试确认
                          </span>
                        )}
                      </div>

                      <div className="mt-1 text-[13.5px] text-stone-600 line-clamp-1 dark:text-slate-400">
                        {job.y1_brutto_eur
                          ? `${job.tariff_label} · 预估单身净额 ~${job.estimated_netto_eur} €/月`
                          : `建议核实是否受集体协议约束（确保首年税前 ≥ ${redlineEur} € 免自保金）`}
                      </div>
                    </div>
                  </div>

                  {/* 卡片底栏操作（阻止冒泡以免误触抽屉） */}
                  <div
                    className="mt-5 flex flex-wrap items-center justify-between gap-2 border-t border-[#EFECE4] pt-4 text-[14px] dark:border-slate-800"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          if (isTracked) onOpenCrm();
                          else onAddToCrm(job);
                        }}
                        className={`inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-[13.5px] font-semibold transition whitespace-nowrap ${
                          isTracked
                            ? 'bg-emerald-50 text-emerald-900 hover:bg-emerald-100 dark:bg-emerald-950/60 dark:text-emerald-300'
                            : 'bg-[#F5F3EE] text-stone-800 hover:bg-stone-200/80 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700'
                        }`}
                      >
                        {isTracked ? (
                          <>
                            <Check className="h-3.5 w-3.5" />
                            <span>已追踪</span>
                          </>
                        ) : (
                          <>
                            <Plus className="h-3.5 w-3.5" />
                            <span>加入追踪</span>
                          </>
                        )}
                      </button>

                      <button
                        type="button"
                        onClick={() => onQuickCopyPrompt(job)}
                        className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-[13.5px] font-medium text-stone-600 transition hover:bg-stone-100 hover:text-stone-900 whitespace-nowrap dark:text-slate-300 dark:hover:bg-slate-800"
                      >
                        <Sparkles className="h-3.5 w-3.5 text-brand-700 dark:text-sky-400" />
                        <span>复制 Gemini 文书 Prompt</span>
                      </button>
                    </div>

                    <button
                      type="button"
                      onClick={() => onSelectJob(job)}
                      className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                    >
                      <span>双语详情 & 原文</span>
                      <ArrowUpRight className="h-4 w-4" />
                    </button>
                  </div>
                </article>
              );
            })}
          </div>

          {visibleCount < filteredJobs.length && (
            <div className="flex justify-center pt-4">
              <button
                type="button"
                onClick={() => setVisibleCount((prev) => prev + PAGE_STEP)}
                className="rounded-xl border border-[#D8D4C8] bg-white px-6 py-3 text-[15px] font-semibold text-stone-800 shadow-sm transition hover:bg-stone-50 dark:border-slate-700 dark:bg-[#151B23] dark:text-slate-200 dark:hover:bg-slate-800"
              >
                加载更多真实岗位（已显示 {displayedJobs.length} / {filteredJobs.length} 条）
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
};
