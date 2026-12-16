import React, { useState } from 'react';
import {
  CheckCheck,
  ChevronDown,
  ChevronUp,
  Copy,
  ExternalLink,
  FileDiff,
  Globe,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import { PolicyPayload, PolicyUpdateItem, RiskLevel } from '../types/intel';

interface PolicyWatcherViewProps {
  policyData: PolicyPayload | null;
  readPolicyIds: Set<string>;
  onMarkRead: (id: string) => void;
  onMarkAllRead: () => void;
  onToast: (msg: string) => void;
}

const RISK_STYLES: Record<RiskLevel, { badge: string; label: string }> = {
  high: { badge: 'bg-rose-100 text-rose-800 border-rose-200', label: '高风险 · 触及红线' },
  medium: { badge: 'bg-amber-100 text-amber-800 border-amber-200', label: '中关注 · 流程/标准微调' },
  low: { badge: 'bg-emerald-100 text-emerald-800 border-emerald-200', label: '低风险 · 基线稳定' },
};

export const PolicyWatcherView: React.FC<PolicyWatcherViewProps> = ({
  policyData,
  readPolicyIds,
  onMarkRead,
  onMarkAllRead,
  onToast,
}) => {
  const [riskFilter, setRiskFilter] = useState<'all' | RiskLevel>('all');
  const [expandedDiffIds, setExpandedDiffIds] = useState<Set<string>>(new Set());

  const sources = policyData?.sources ?? [];
  const updates = (policyData?.updates ?? []).filter(
    (u) => riskFilter === 'all' || u.risk_level === riskFilter
  );

  const toggleDiff = (id: string) => {
    setExpandedDiffIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleCopyPolicyToGemini = async (item: PolicyUpdateItem) => {
    const prompt = `请你作为精通德国 §16a 职业培训签证与公立医院 TVAöD 薪资体系的留德政策顾问，帮我深度解读以下网页监控变更对我（国内 BME 本科生 DIY 申请双元制、首年免自保金红线 ≥1,048€ 税前、总预算 3–4 万 RMB）的具体影响与应对步骤：

- 监控源：${item.source_name} (${item.source_url})
- 检测时间：${item.detected_at}
- 风险级别：${item.risk_level.toUpperCase()}
- 标题：${item.zh_title}
- 摘要：${item.zh_change_summary}
- 初步影响评估：${item.bme_impact_assessment}
- 网页快照 Diff 片段：
${item.diff_preview || '(无原始 Diff 片段)'}`;

    try {
      await navigator.clipboard.writeText(prompt);
      onMarkRead(item.id);
      onToast('已复制该条政策变动解读 Prompt 至剪贴板，并标记为已读');
    } catch {
      onToast('复制受限，请手动复制文本');
    }
  };

  return (
    <div className="space-y-6">
      {/* 1. 四大官方监控源快照健康矩阵 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col justify-between gap-2 border-b border-slate-100 pb-3 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              政策与薪资自动变动监控源（<code>scripts/watch_policies.py</code>）
            </h2>
            <p className="text-xs text-slate-500">
              BeautifulSoup 纯文本降噪 + SHA-256 快照哈希 + difflib 增量对比；仅实质内容变化时唤醒 Gemini 评估
            </p>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
            <ShieldCheck className="h-3.5 w-3.5" />
            {policyData?.meta.overall_status_label ?? '监控正常'}
          </span>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
          {sources.map((src) => (
            <div
              key={src.id}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/60 p-3.5"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-slate-900">
                    <Globe className="h-3.5 w-3.5 shrink-0 text-sky-700" />
                    <span>{src.zh_name}</span>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[10px] font-semibold ${
                      src.last_status === 'changed'
                        ? 'bg-amber-100 text-amber-800'
                        : src.last_status === 'unreachable'
                          ? 'bg-slate-200 text-slate-600'
                          : 'bg-emerald-100 text-emerald-800'
                    }`}
                  >
                    {src.last_status}
                  </span>
                </div>
                <div className="mt-0.5 text-[11px] text-slate-500">{src.de_name}</div>
                <div className="mt-2 rounded-lg bg-white px-2.5 py-1.5 text-[11px] text-slate-700 border border-slate-200/70">
                  盯防指标：{src.focus_metric}
                </div>
              </div>

              <div className="mt-2.5 flex items-center justify-between text-[10px] text-slate-400">
                <span className="font-mono">Hash: {src.content_hash}</span>
                <a
                  href={src.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-0.5 font-semibold text-sky-700 hover:underline"
                >
                  <span>核查源网页</span>
                  <ExternalLink className="h-2.5 w-2.5" />
                </a>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 2. 政策变更日志时间线 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3.5">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="mr-1 text-sm font-bold text-slate-900">监控时间线与影响评估日志</span>
            {(['all', 'high', 'medium', 'low'] as const).map((lvl) => (
              <button
                key={lvl}
                type="button"
                onClick={() => setRiskFilter(lvl)}
                className={`rounded-lg px-2.5 py-1 text-xs font-medium transition ${
                  riskFilter === lvl
                    ? 'bg-slate-900 text-white'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                }`}
              >
                {lvl === 'all' ? '全部等级' : lvl === 'high' ? '高风险' : lvl === 'medium' ? '中关注' : '低风险/基线'}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={onMarkAllRead}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <CheckCheck className="h-3.5 w-3.5" />
            <span>全部标为已读</span>
          </button>
        </div>

        <div className="mt-5 relative border-l-2 border-slate-200 ml-2.5 space-y-5 pl-5">
          {updates.map((upd) => {
            const isUnread = !readPolicyIds.has(upd.id);
            const riskMeta = RISK_STYLES[upd.risk_level] ?? RISK_STYLES.low;
            const diffOpen = expandedDiffIds.has(upd.id);

            return (
              <article
                key={upd.id}
                onClick={() => {
                  if (isUnread) onMarkRead(upd.id);
                }}
                className={`relative rounded-2xl border p-4 transition ${
                  isUnread
                    ? 'border-slate-300 bg-white shadow-sm'
                    : 'border-slate-200 bg-slate-50/40'
                }`}
              >
                {/* 时间线圆点 */}
                <span
                  className={`absolute -left-[27px] top-5 h-3 w-3 rounded-full border-2 border-white ${
                    upd.risk_level === 'high'
                      ? 'bg-rose-600'
                      : upd.risk_level === 'medium'
                        ? 'bg-amber-500'
                        : 'bg-emerald-500'
                  }`}
                />

                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`rounded-md border px-2 py-0.5 text-[11px] font-semibold ${riskMeta.badge}`}>
                      {riskMeta.label}
                    </span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600">
                      {upd.data_origin === 'live_diff' ? '🟢 实抓网页 Diff' : '📘 初始化基线核验'}
                    </span>
                    {isUnread && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-rose-600 px-2 py-0.5 text-[10px] font-bold text-white">
                        NEW 未读
                      </span>
                    )}
                  </div>
                  <span className="font-mono text-[11px] text-slate-400 tabular-nums">
                    {upd.detected_at.replace('T', ' ').replace('Z', ' UTC')}
                  </span>
                </div>

                <h3 className="mt-2 text-sm font-bold text-slate-900">{upd.zh_title}</h3>
                <div className="mt-0.5 text-[11px] text-slate-500">监控源：{upd.source_name}</div>

                <p className="mt-2.5 text-xs leading-relaxed text-slate-700">{upd.zh_change_summary}</p>

                <div className="mt-3 grid grid-cols-1 gap-2.5 md:grid-cols-2">
                  <div className="rounded-xl border border-sky-100 bg-sky-50/50 p-3 text-xs leading-relaxed text-sky-950">
                    <div className="font-semibold text-sky-800">对 BME & §16a 免自保金红线的影响评估</div>
                    <p className="mt-1 text-[11px]">{upd.bme_impact_assessment}</p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs leading-relaxed text-slate-800">
                    <div className="flex items-center gap-1 font-semibold text-slate-900">
                      <ShieldAlert className="h-3.5 w-3.5 text-slate-700" />
                      <span>建议应对行动</span>
                    </div>
                    <p className="mt-1 text-[11px]">{upd.action_required}</p>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
                  <div className="flex items-center gap-2">
                    {upd.diff_preview && (
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          toggleDiff(upd.id);
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                      >
                        <FileDiff className="h-3 w-3" />
                        <span>{diffOpen ? '收起文本 Diff' : '查看快照 Diff'}</span>
                        {diffOpen ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleCopyPolicyToGemini(upd);
                      }}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                    >
                      <Copy className="h-3 w-3" />
                      <span>复制给 Gemini 解读</span>
                    </button>
                  </div>

                  <a
                    href={upd.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={(e) => e.stopPropagation()}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 hover:text-sky-900"
                  >
                    <span>打开官方源页面</span>
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </div>

                {diffOpen && upd.diff_preview && (
                  <pre className="mt-3 overflow-x-auto rounded-xl bg-slate-950 p-3 font-mono text-[11px] leading-relaxed text-slate-100">
                    {upd.diff_preview}
                  </pre>
                )}
              </article>
            );
          })}
        </div>
      </div>
    </div>
  );
};
