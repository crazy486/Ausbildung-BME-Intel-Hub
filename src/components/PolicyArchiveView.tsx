import React, { useEffect, useMemo, useState } from 'react';
import {
  ArrowLeftRight,
  BookOpen,
  CalendarClock,
  Copy,
  ExternalLink,
  FileDiff,
  FileText,
  ShieldCheck,
} from 'lucide-react';
import {
  ArchiveIndexPayload,
  ArchiveSnapshotFull,
  ArchiveSourceItem,
  RiskLevel,
} from '../types/intel';
import { computeLineDiff } from '../utils/diff';

interface PolicyArchiveViewProps {
  archiveIndex: ArchiveIndexPayload | null;
  selectedSourceId: string;
  onSelectSourceId: (sourceId: string) => void;
  onOpenInDocHub: (docId: string, openInDiff?: boolean) => void;
  onToast: (msg: string) => void;
}

const RISK_META: Record<RiskLevel, { label: string; style: string }> = {
  high: {
    label: '高重要度 · 触及红线/核心法条',
    style: 'bg-rose-50 text-rose-900 border-rose-200 dark:bg-rose-950/50 dark:text-rose-200 dark:border-rose-800/70',
  },
  medium: {
    label: '中重要度 · 集体调薪/流程升级',
    style: 'bg-amber-50 text-amber-900 border-amber-200 dark:bg-amber-950/50 dark:text-amber-200 dark:border-amber-800/70',
  },
  low: {
    label: '常规归档 · 巡检基线核验',
    style: 'bg-emerald-50 text-emerald-900 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-200 dark:border-emerald-800/70',
  },
};

export const PolicyArchiveView: React.FC<PolicyArchiveViewProps> = ({
  archiveIndex,
  selectedSourceId,
  onSelectSourceId,
  onOpenInDocHub,
  onToast,
}) => {
  const sources = archiveIndex?.sources ?? [];
  const activeSource: ArchiveSourceItem | undefined = useMemo(
    () => sources.find((s) => s.id === selectedSourceId) ?? sources[0],
    [sources, selectedSourceId]
  );

  const versions = activeSource?.versions ?? [];
  const [baseDate, setBaseDate] = useState<string>('');
  const [targetDate, setTargetDate] = useState<string>('');
  const [viewMode, setViewMode] = useState<'compare' | 'snapshot'>('compare');
  const [snapCache, setSnapCache] = useState<Record<string, ArchiveSnapshotFull>>({});
  const [loadingSnap, setLoadingSnap] = useState<boolean>(false);

  // 切换信息源时自动选中「倒数第二版 ↔ 最新版」进行直观对比
  useEffect(() => {
    if (!versions.length) return;
    if (versions.length >= 2) {
      setBaseDate(versions[versions.length - 2].date);
      setTargetDate(versions[versions.length - 1].date);
      setViewMode('compare');
    } else {
      setBaseDate(versions[0].date);
      setTargetDate(versions[0].date);
      setViewMode('snapshot');
    }
  }, [activeSource?.id, versions]);

  const base = import.meta.env.BASE_URL || './';

  // 按需加载选中的两个日期快照 JSON
  useEffect(() => {
    if (!activeSource) return;
    const datesNeeded = Array.from(new Set([baseDate, targetDate].filter(Boolean)));
    const missing = datesNeeded.filter((dt) => !snapCache[`${activeSource.id}::${dt}`]);
    if (missing.length === 0) return;

    let cancelled = false;
    setLoadingSnap(true);

    Promise.all(
      missing.map(async (dt) => {
        const verMeta = activeSource.versions.find((v) => v.date === dt);
        const path = verMeta ? verMeta.snapshot_path : `archive/policies/${activeSource.id}/${dt}.json`;
        const resp = await fetch(`${base}${path}`);
        if (!resp.ok) throw new Error('加载历史快照失败');
        const json = (await resp.json()) as ArchiveSnapshotFull;
        return [`${activeSource.id}::${dt}`, json] as const;
      })
    )
      .then((entries) => {
        if (!cancelled) {
          setSnapCache((prev) => {
            const next = { ...prev };
            entries.forEach(([k, v]) => {
              next[k] = v;
            });
            return next;
          });
        }
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoadingSnap(false);
      });

    return () => {
      cancelled = true;
    };
  }, [activeSource, base, baseDate, targetDate, snapCache]);

  const baseSnap = activeSource && baseDate ? snapCache[`${activeSource.id}::${baseDate}`] : undefined;
  const targetSnap = activeSource && targetDate ? snapCache[`${activeSource.id}::${targetDate}`] : undefined;

  const computedDiff = useMemo(() => {
    if (!baseSnap || !targetSnap) return null;
    if (baseDate === targetDate) {
      const lines = targetSnap.raw_text.split(/\r?\n/);
      return {
        ops: lines.map((text) => ({ type: 'unchanged' as const, text })),
        addedCount: 0,
        removedCount: 0,
      };
    }
    return computeLineDiff(baseSnap.raw_text, targetSnap.raw_text);
  }, [baseSnap, targetSnap, baseDate, targetDate]);

  const handleCopyArchiveDiffPrompt = async () => {
    if (!activeSource || !targetSnap) return;
    const diffText = computedDiff
      ? computedDiff.ops
          .map((op) => `${op.type === 'added' ? '+ ' : op.type === 'removed' ? '- ' : '  '}${op.text}`)
          .join('\n')
      : targetSnap.raw_text;

    const prompt = `请你作为精通德国 §16a 职业培训签证、公立医院集体薪资（TVAöD/TVA-L）与德国国籍居留法的政策顾问，帮我对比分析以下历史存档变动对我（国内 BME 本科生 DIY 申请双元制、首年免自保金红线 ≥1,048€ 税前、总预算 3–4 万 RMB）的具体影响：

- 信息源：${activeSource.zh_name} (${activeSource.official_url})
- 对比区间：${baseDate} → ${targetDate}（${targetSnap.version_label}）
- 存档摘要：${targetSnap.summary_zh}
- 逐行比对内容：
${diffText}`;

    try {
      await navigator.clipboard.writeText(prompt);
      onToast('已复制跨版本政策对比 Prompt，可直接粘贴至 Gemini 深度研判');
    } catch {
      onToast('复制受限，请手动复制文本');
    }
  };

  const targetRisk = RISK_META[targetSnap?.risk_level ?? 'low'] ?? RISK_META.low;

  return (
    <div className="space-y-6">
      {/* 档案馆顶部总览说明条 */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-[#E4E1D8] bg-white px-6 py-5 sm:flex-row sm:items-center dark:border-slate-800 dark:bg-[#151B23]">
        <div>
          <h1 className="text-xl font-bold text-stone-900 dark:text-white">
            政策与薪资多版本历史档案馆（Policy Archive）
          </h1>
          <p className="mt-0.5 text-[14.5px] text-stone-600 dark:text-slate-300">
            按「具体信息源 × 历史时间点」永久留存每次修订快照，支持同一信源任意两个日期跨版本逐行红绿 Diff 回溯
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-[13.5px]">
          <span className="inline-flex items-center gap-1.5 rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] px-3.5 py-2 font-medium text-stone-700 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300">
            <ShieldCheck className="h-4 w-4 text-emerald-700 dark:text-emerald-400" />
            监控信源：{archiveIndex?.meta.total_sources ?? 8} 个 · 历史快照：{archiveIndex?.meta.total_snapshots ?? 20} 份
          </span>
        </div>
      </div>

      {/* 双维度主体：左侧「按信息源筛选」，右侧「按历史日期翻阅 & 任意两版 Diff 对比」 */}
      <div className="grid grid-cols-1 gap-7 lg:grid-cols-12 items-start">
        {/* 左栏：8 大监控源选择器 */}
        <aside className="lg:col-span-4 space-y-2.5 lg:sticky lg:top-20">
          {sources.map((src) => {
            const selected = src.id === activeSource?.id;
            return (
              <button
                key={src.id}
                type="button"
                onClick={() => onSelectSourceId(src.id)}
                className={`w-full rounded-xl border p-4 text-left transition ${
                  selected
                    ? 'border-brand-700 bg-white shadow-sm ring-1 ring-brand-700/20 dark:border-sky-500 dark:bg-[#18202B]'
                    : 'border-[#E6E3DA] bg-[#FCFBF9] hover:border-stone-300 hover:bg-white dark:border-slate-800 dark:bg-[#12171F] dark:hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[13px] font-medium text-stone-600 whitespace-nowrap dark:bg-slate-800 dark:text-slate-300">
                    {src.category_label}
                  </span>
                  <span className="font-mono text-[13px] font-semibold text-brand-700 tabular-nums whitespace-nowrap dark:text-sky-400">
                    {src.version_count} 个历史节点
                  </span>
                </div>

                <div
                  className={`mt-2 text-[15px] font-bold leading-snug ${
                    selected ? 'text-brand-800 dark:text-sky-300' : 'text-stone-900 dark:text-slate-100'
                  }`}
                >
                  {src.zh_name}
                </div>

                <div className="mt-2 flex items-center justify-between text-[13px] text-stone-500 dark:text-slate-400">
                  <span className="font-mono tabular-nums whitespace-nowrap">最新归档: {src.latest_date}</span>
                  <span className="font-mono text-[12.5px] whitespace-nowrap">#{src.latest_hash.slice(0, 8)}</span>
                </div>
              </button>
            );
          })}
        </aside>

        {/* 右栏：时间轴节点 + 任意两版对比引擎 */}
        <div className="lg:col-span-8 space-y-6">
          {activeSource && (
            <div className="rounded-2xl border border-[#E4E1D8] bg-white p-6 sm:p-8 space-y-6 dark:border-slate-800 dark:bg-[#151B23]">
              {/* 信源头部与关联跳转 */}
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#ECE9E0] pb-5 dark:border-slate-800">
                <div className="space-y-1">
                  <h2 className="text-xl font-bold text-stone-900 dark:text-white">{activeSource.zh_name}</h2>
                  <div className="font-mono text-[14px] text-stone-500 dark:text-slate-400">
                    {activeSource.de_name}
                  </div>
                  <div className="pt-1 text-[14px] text-stone-600 dark:text-slate-300">
                    盯防核心指标：<strong>{activeSource.focus_metric}</strong>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={() => onOpenInDocHub(activeSource.doc_id, false)}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCD8CE] bg-[#FAF9F6] px-3.5 py-2 text-[14px] font-semibold text-stone-800 transition hover:bg-stone-100 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  >
                    <BookOpen className="h-4 w-4 text-brand-700 dark:text-sky-400" />
                    <span>在官方文件库精读</span>
                  </button>
                  <a
                    href={activeSource.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-[14px] font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                  >
                    <span>官网出处</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>

              {/* 1. 可视化历史归档日期节点轴（点击任意日期快速切换查阅） */}
              <div>
                <div className="mb-2.5 flex items-center gap-2 text-[13.5px] font-semibold text-stone-600 dark:text-slate-300">
                  <CalendarClock className="h-4 w-4 text-brand-700 dark:text-sky-400" />
                  <span>历史存档时间轴（点击日期可查阅当期快照）：</span>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                  {versions.map((ver, idx) => {
                    const isTarget = ver.date === targetDate;
                    const isBase = ver.date === baseDate && viewMode === 'compare';
                    return (
                      <button
                        key={ver.date}
                        type="button"
                        onClick={() => {
                          setTargetDate(ver.date);
                          if (idx > 0) {
                            setBaseDate(versions[idx - 1].date);
                          } else {
                            setBaseDate(ver.date);
                          }
                        }}
                        className={`rounded-xl border p-3.5 text-left transition ${
                          isTarget
                            ? 'border-brand-700 bg-brand-50/50 dark:border-sky-500 dark:bg-sky-950/30'
                            : isBase
                              ? 'border-stone-400 bg-stone-50 dark:border-slate-600 dark:bg-slate-800/60'
                              : 'border-[#E6E3DA] bg-[#FCFBF9] hover:border-stone-300 dark:border-slate-800 dark:bg-[#10151C]'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[14px] font-bold text-stone-900 tabular-nums whitespace-nowrap dark:text-white">
                            {ver.date}
                          </span>
                          <span className="rounded px-1.5 py-0.5 text-[12.5px] font-semibold bg-white border border-stone-200 text-stone-600 whitespace-nowrap dark:bg-slate-900 dark:border-slate-700 dark:text-slate-300">
                            {isTarget ? '当前查看' : isBase ? '对比旧版' : `v${idx + 1}`}
                          </span>
                        </div>
                        <div className="mt-1 text-[13.5px] font-medium text-stone-700 line-clamp-1 dark:text-slate-300">
                          {ver.version_label}
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* 2. 任意两版跨日期对比控制器 */}
              <div className="flex flex-col justify-between gap-4 rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] p-4 sm:flex-row sm:items-center dark:border-slate-800 dark:bg-[#10151C]">
                <div className="flex flex-wrap items-center gap-2.5 text-[14px]">
                  <label className="inline-flex items-center gap-1.5">
                    <span className="text-stone-500 whitespace-nowrap dark:text-slate-400">基准旧版:</span>
                    <select
                      aria-label="选择基准旧版归档日期"
                      value={baseDate}
                      onChange={(e) => {
                        setBaseDate(e.target.value);
                        setViewMode('compare');
                      }}
                      className="rounded-lg border border-[#D8D4C8] bg-white px-2.5 py-1.5 font-mono text-[13.5px] font-semibold text-stone-800 focus:border-brand-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                    >
                      {versions.map((v, idx) => (
                        <option key={v.date} value={v.date}>
                          {v.date} (v{idx + 1})
                        </option>
                      ))}
                    </select>
                  </label>

                  <ArrowLeftRight className="h-4 w-4 text-stone-400 shrink-0" />

                  <label className="inline-flex items-center gap-1.5">
                    <span className="text-stone-500 whitespace-nowrap dark:text-slate-400">目标新版:</span>
                    <select
                      aria-label="选择对比目标归档日期"
                      value={targetDate}
                      onChange={(e) => setTargetDate(e.target.value)}
                      className="rounded-lg border border-[#D8D4C8] bg-white px-2.5 py-1.5 font-mono text-[13.5px] font-semibold text-stone-800 focus:border-brand-700 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                    >
                      {versions.map((v, idx) => (
                        <option key={v.date} value={v.date}>
                          {v.date} (v{idx + 1})
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                {/* 视图切换：跨版 Diff vs 当日完整快照 */}
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => setViewMode('compare')}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[13.5px] font-semibold transition whitespace-nowrap ${
                      viewMode === 'compare'
                        ? 'bg-emerald-800 text-white dark:bg-emerald-600'
                        : 'bg-white text-stone-700 border border-stone-200 hover:bg-stone-100 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300'
                    }`}
                  >
                    <FileDiff className="h-4 w-4" />
                    <span>跨版红绿 Diff</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setViewMode('snapshot')}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[13.5px] font-semibold transition whitespace-nowrap ${
                      viewMode === 'snapshot'
                        ? 'bg-stone-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-white text-stone-700 border border-stone-200 hover:bg-stone-100 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300'
                    }`}
                  >
                    <FileText className="h-4 w-4" />
                    <span>{targetDate} 完整快照</span>
                  </button>
                </div>
              </div>

              {/* 3. 当前版本影响评估摘要卡 */}
              {targetSnap && (
                <div className="rounded-xl border border-[#E6E3DA] bg-[#FCFBF9] p-5 space-y-3 dark:border-slate-800 dark:bg-[#10151C]">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className={`rounded-md border px-2.5 py-0.5 text-[13px] font-semibold whitespace-nowrap ${targetRisk.style}`}>
                        {targetRisk.label}
                      </span>
                      <span className="text-[15.5px] font-bold text-stone-900 dark:text-white">
                        {targetSnap.version_label}
                      </span>
                    </div>

                    <button
                      type="button"
                      onClick={() => void handleCopyArchiveDiffPrompt()}
                      className="inline-flex items-center gap-1.5 text-[13.5px] font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                    >
                      <Copy className="h-3.5 w-3.5" />
                      <span>复制此版本 Diff 给 Gemini 解读</span>
                    </button>
                  </div>

                  <p className="text-[15px] leading-relaxed text-stone-800 dark:text-slate-200">
                    <strong>变更摘要：</strong>
                    {targetSnap.summary_zh}
                  </p>
                  <p className="text-[14.5px] leading-relaxed text-stone-600 dark:text-slate-300">
                    <strong>对 BME 申请与红线的影响：</strong>
                    {targetSnap.bme_impact_zh}
                  </p>
                </div>
              )}

              {/* 4. 逐行红删绿增 Diff 渲染器 / 单版本完整快照阅读器 */}
              {loadingSnap && (!targetSnap || !baseSnap) ? (
                <div className="py-12 text-center text-[15px] text-stone-500">正在读取历史快照档案...</div>
              ) : viewMode === 'compare' && computedDiff ? (
                <div className="overflow-hidden rounded-xl border border-[#E4E1D8] dark:border-slate-800">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECE9E0] bg-[#F5F3EE] px-4 py-2.5 font-mono text-[13px] text-stone-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
                    <span>
                      对比快照: {baseDate} → {targetDate}
                    </span>
                    <div className="flex items-center gap-3 tabular-nums">
                      <span className="font-bold text-emerald-800 dark:text-emerald-400">
                        +{computedDiff.addedCount} 行新增
                      </span>
                      <span className="font-bold text-rose-800 dark:text-rose-400">
                        −{computedDiff.removedCount} 行删除
                      </span>
                    </div>
                  </div>

                  {baseDate === targetDate ? (
                    <div className="bg-amber-50/50 px-4 py-2.5 text-[13.5px] text-amber-900 border-b border-amber-200/70 dark:bg-amber-950/30 dark:text-amber-200 dark:border-amber-900/50">
                      提示：基准旧版与目标新版选择了同一天（{targetDate}），以下展示当日完整基线内容；在上方下拉框切换不同日期即可查看红绿增删对比。
                    </div>
                  ) : null}

                  <div className="divide-y divide-[#F0EDE6] bg-white font-mono text-[14px] leading-relaxed dark:divide-slate-800/70 dark:bg-[#0E131A]">
                    {computedDiff.ops.map((op, idx) => {
                      if (op.type === 'removed') {
                        return (
                          <div
                            key={idx}
                            className="flex items-start gap-3 bg-rose-50/85 px-4 py-2 text-rose-950 dark:bg-rose-950/45 dark:text-rose-200"
                          >
                            <span className="w-6 shrink-0 select-none text-right text-[12.5px] text-rose-500">
                              −
                            </span>
                            <span className="line-through decoration-rose-500/80 whitespace-pre-wrap">
                              {op.text}
                            </span>
                          </div>
                        );
                      }
                      if (op.type === 'added') {
                        return (
                          <div
                            key={idx}
                            className="flex items-start gap-3 bg-emerald-50/90 px-4 py-2 font-medium text-emerald-950 dark:bg-emerald-950/45 dark:text-emerald-200"
                          >
                            <span className="w-6 shrink-0 select-none text-right text-[12.5px] text-emerald-600">
                              +
                            </span>
                            <span className="whitespace-pre-wrap">{op.text}</span>
                          </div>
                        );
                      }
                      return (
                        <div
                          key={idx}
                          className="flex items-start gap-3 px-4 py-1.5 text-stone-700 dark:text-slate-300"
                        >
                          <span className="w-6 shrink-0 select-none text-right text-[12.5px] text-stone-400">
                            {idx + 1}
                          </span>
                          <span className="whitespace-pre-wrap">{op.text}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : targetSnap ? (
                <div className="overflow-hidden rounded-xl border border-[#E4E1D8] dark:border-slate-800">
                  <div className="flex items-center justify-between border-b border-[#ECE9E0] bg-[#F5F3EE] px-4 py-2.5 font-mono text-[13px] text-stone-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
                    <span>存档日期: {targetSnap.date}</span>
                    <span>SHA-256: {targetSnap.content_hash}</span>
                  </div>
                  <pre className="p-5 font-mono text-[14.5px] leading-relaxed text-stone-800 whitespace-pre-wrap bg-[#FCFBF9] dark:bg-[#0E131A] dark:text-slate-200">
                    {targetSnap.raw_text}
                  </pre>
                </div>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
