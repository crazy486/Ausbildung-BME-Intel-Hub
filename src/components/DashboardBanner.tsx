import React from 'react';
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  Database,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { JobsPayload, PolicyPayload, ViewTab } from '../types/intel';
import { PrepTimelineMetrics } from '../utils/timeline';

interface DashboardBannerProps {
  policyData: PolicyPayload | null;
  jobsData: JobsPayload | null;
  timeline: PrepTimelineMetrics;
  unreadPolicyCount: number;
  onChangeStartDate: (newDate: string) => void;
  onNavigate: (tab: ViewTab) => void;
}

function formatShortTime(iso?: string): string {
  if (!iso) return '加载中...';
  return iso.replace('T', ' ').replace(/:\d{2}Z$/, ' UTC');
}

function renderCountdownBadge(days: number): React.ReactNode {
  if (days > 60) {
    return <span className="font-mono font-semibold text-slate-900 tabular-nums">剩 {days} 天</span>;
  }
  if (days > 0) {
    return <span className="font-mono font-semibold text-amber-700 tabular-nums">冲刺 {days} 天</span>;
  }
  return <span className="font-mono font-semibold text-emerald-700 tabular-nums">已到节点 ({Math.abs(days)}天)</span>;
}

export const DashboardBanner: React.FC<DashboardBannerProps> = ({
  policyData,
  jobsData,
  timeline,
  unreadPolicyCount,
  onChangeStartDate,
  onNavigate,
}) => {
  const bruttoRedline = policyData?.meta.redline_brutto_eur ?? 1048;
  const nettoRedline = policyData?.meta.redline_netto_eur ?? 822;
  const policyChanged = policyData?.meta.overall_status === 'changed';

  const allJobs = jobsData?.jobs ?? [];
  const highMatchCount = allJobs.filter((j) => j.bme_match_score >= 8 && j.stipend_status !== 'risk').length;
  const liveCount = jobsData?.meta.live_count ?? 0;
  const sampleCount = jobsData?.meta.sample_count ?? allJobs.length;

  return (
    <section
      aria-label="核心红线与备战进度驾驶舱"
      className="border-b border-slate-200 bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/85"
    >
      <div className="mx-auto max-w-7xl px-4 py-3.5 sm:px-6">
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-3">
          {/* 卡片 1：§16a 免自保金薪资红线 & 预算底线 */}
          <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 transition-colors hover:border-slate-300">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-100 text-emerald-700">
                  <ShieldCheck className="h-4 w-4" />
                </div>
                <div>
                  <div className="text-xs font-medium text-slate-500">§16a 签证免自保金薪资红线</div>
                  <div className="font-mono text-base font-bold tracking-tight text-slate-900 tabular-nums">
                    ≥ {bruttoRedline.toLocaleString()} € <span className="text-xs font-normal text-slate-500">税前</span>{' '}
                    <span className="text-slate-300">/</span> ≥ {nettoRedline} €{' '}
                    <span className="text-xs font-normal text-slate-500">净额</span>
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={() => onNavigate('policies')}
                className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium transition ${
                  policyChanged
                    ? 'bg-amber-100 text-amber-800 hover:bg-amber-200'
                    : 'bg-emerald-100 text-emerald-800 hover:bg-emerald-200'
                }`}
              >
                {policyChanged ? (
                  <>
                    <AlertTriangle className="h-3 w-3" />
                    检测到变动
                  </>
                ) : (
                  <>
                    <CheckCircle2 className="h-3 w-3" />
                    监控正常
                  </>
                )}
              </button>
            </div>

            <div className="mt-2.5 flex flex-wrap items-center justify-between gap-x-2 gap-y-1 border-t border-slate-200/80 pt-2 text-[11px] text-slate-500">
              <span className="font-medium text-slate-700">DIY 预算底线：3–4 万 RMB · 拒中介</span>
              <span className="font-mono tabular-nums">核查: {formatShortTime(policyData?.meta.last_checked_at)}</span>
            </div>
          </div>

          {/* 卡片 2：18 个月备战倒计时进度条 */}
          <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 transition-colors hover:border-slate-300">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-slate-900 text-white">
                  <Calendar className="h-4 w-4" />
                </div>
                <div>
                  <div className="text-xs font-medium text-slate-500">18 个月 DIY 备战时间轴</div>
                  <div className="text-xs font-semibold text-slate-900">{timeline.currentPhaseLabel}</div>
                </div>
              </div>

              <label className="flex items-center gap-1 text-[11px] text-slate-500">
                <span>启动:</span>
                <input
                  type="date"
                  aria-label="设置 18 个月备战启动日期"
                  value={timeline.startDateStr}
                  onChange={(e) => {
                    if (e.target.value) onChangeStartDate(e.target.value);
                  }}
                  className="rounded border border-slate-300 bg-white px-1.5 py-0.5 font-mono text-[11px] text-slate-800 focus:border-slate-900 focus:outline-none"
                />
              </label>
            </div>

            {/* 刻度进度条：标出 M10(55.5%) 与 M14(77.7%) 锚点 */}
            <div className="mt-2.5">
              <div className="relative h-2 w-full overflow-hidden rounded-full bg-slate-200">
                <div
                  className="h-full rounded-full bg-slate-900 transition-all duration-300"
                  style={{ width: `${Math.min(100, Math.max(2, timeline.progressPercent))}%` }}
                />
                <div
                  title="第 10 个月末：德语 B1 节点"
                  className="absolute top-0 h-full w-0.5 bg-sky-500"
                  style={{ left: '55.5%' }}
                />
                <div
                  title="第 14 个月末：德语 B2 节点"
                  className="absolute top-0 h-full w-0.5 bg-amber-500"
                  style={{ left: '77.8%' }}
                />
              </div>

              <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-600">
                <span>
                  <strong className="text-sky-700">M10 B1</strong> ({timeline.b1TargetDateStr.slice(2)}):{' '}
                  {renderCountdownBadge(timeline.daysToB1)}
                </span>
                <span>
                  <strong className="text-amber-700">M14 B2</strong> ({timeline.b2TargetDateStr.slice(2)}):{' '}
                  {renderCountdownBadge(timeline.daysToB2)}
                </span>
              </div>
            </div>
          </div>

          {/* 卡片 3：情报库健康度 */}
          <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 transition-colors hover:border-slate-300">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-sky-100 text-sky-700">
                  <Database className="h-4 w-4" />
                </div>
                <div>
                  <div className="text-xs font-medium text-slate-500">BME 情报库健康度</div>
                  <div className="flex items-baseline gap-2">
                    <button
                      type="button"
                      onClick={() => onNavigate('jobs')}
                      className="font-mono text-base font-bold text-slate-900 hover:text-sky-700 tabular-nums"
                    >
                      {allJobs.length} <span className="text-xs font-normal text-slate-500">对口岗位</span>
                    </button>
                    <span className="text-xs text-emerald-700 font-medium tabular-nums">
                      ({highMatchCount} 个 ≥8分精选)
                    </span>
                  </div>
                </div>
              </div>

              <button
                type="button"
                onClick={() => onNavigate('policies')}
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium transition ${
                  unreadPolicyCount > 0
                    ? 'bg-rose-100 text-rose-800 hover:bg-rose-200'
                    : 'bg-slate-200/80 text-slate-700 hover:bg-slate-300/80'
                }`}
              >
                <Sparkles className="h-3 w-3" />
                未读政策 {unreadPolicyCount}
              </button>
            </div>

            <div className="mt-2.5 flex flex-wrap items-center justify-between gap-x-2 gap-y-1 border-t border-slate-200/80 pt-2 text-[11px] text-slate-500">
              <span>
                数据源:{' '}
                {liveCount > 0 ? (
                  <strong className="text-emerald-700">实抓 {liveCount} + 示例 {sampleCount}</strong>
                ) : (
                  <strong className="text-slate-700">基准示例 {sampleCount} 条 (就绪)</strong>
                )}
              </span>
              <span className="font-mono tabular-nums">更新: {formatShortTime(jobsData?.meta.updated_at)}</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
