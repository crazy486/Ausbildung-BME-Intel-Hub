import React, { useEffect, useMemo, useState } from 'react';
import {
  BookOpen,
  CheckSquare,
  Download,
  ExternalLink,
  FileDiff,
  FileText,
  History,
  Layers,
  ShieldCheck,
  Square,
} from 'lucide-react';
import {
  DocCategory,
  DocsIndexPayload,
  OfficialDocFull,
  OfficialDocSummary,
} from '../types/intel';

interface DocumentHubViewProps {
  docsIndex: DocsIndexPayload | null;
  selectedDocId: string;
  initialDiffMode?: boolean;
  checkedItems: Set<string>;
  onSelectDocId: (docId: string) => void;
  onToggleChecklistItem: (itemId: string) => void;
  onJumpToArchive: (sourceId: string) => void;
  onNavigatePortals: () => void;
}

type ReaderMode = 'bilingual' | 'diff' | 'original';

const DOC_CATEGORY_TABS: { id: 'all' | DocCategory; label: string }[] = [
  { id: 'all', label: '全部元文件' },
  { id: 'visa_16a', label: '签证与递签合规' },
  { id: 'salary_tarif', label: '集体薪资与红线' },
  { id: 'beruf_anerkennung', label: '职业大纲与认证' },
  { id: 'long_term_horizon', label: '永居团聚与跨国' },
];

export const DocumentHubView: React.FC<DocumentHubViewProps> = ({
  docsIndex,
  selectedDocId,
  initialDiffMode = false,
  checkedItems,
  onSelectDocId,
  onToggleChecklistItem,
  onJumpToArchive,
  onNavigatePortals,
}) => {
  const [categoryFilter, setCategoryFilter] = useState<'all' | DocCategory>('all');
  const [readerMode, setReaderMode] = useState<ReaderMode>(initialDiffMode ? 'diff' : 'bilingual');
  const [originalSubTab, setOriginalSubTab] = useState<'pdf' | 'txt'>('pdf');
  const [docCache, setDocCache] = useState<Record<string, OfficialDocFull>>({});
  const [rawTxtCache, setRawTxtCache] = useState<Record<string, string>>({});
  const [loadingDoc, setLoadingDoc] = useState<boolean>(false);

  useEffect(() => {
    setReaderMode(initialDiffMode ? 'diff' : 'bilingual');
  }, [selectedDocId, initialDiffMode]);

  const allDocs = docsIndex?.documents ?? [];
  const filteredDocs = useMemo(
    () => allDocs.filter((d) => categoryFilter === 'all' || d.category === categoryFilter),
    [allDocs, categoryFilter]
  );

  const activeSummary: OfficialDocSummary | undefined = useMemo(
    () => allDocs.find((d) => d.id === selectedDocId) ?? filteredDocs[0] ?? allDocs[0],
    [allDocs, filteredDocs, selectedDocId]
  );

  const activeDocId = activeSummary?.id ?? '';
  const fullDoc = activeDocId ? docCache[activeDocId] : undefined;
  const base = import.meta.env.BASE_URL || './';

  useEffect(() => {
    if (!activeDocId || docCache[activeDocId]) return;
    let cancelled = false;
    setLoadingDoc(true);
    fetch(`${base}docs/parsed/${activeDocId}.json`)
      .then((r) => {
        if (!r.ok) throw new Error('加载解析文档失败');
        return r.json() as Promise<OfficialDocFull>;
      })
      .then((data) => {
        if (!cancelled) {
          setDocCache((prev) => ({ ...prev, [activeDocId]: data }));
        }
      })
      .catch(() => {
        // ignore
      })
      .finally(() => {
        if (!cancelled) setLoadingDoc(false);
      });
    return () => {
      cancelled = true;
    };
  }, [activeDocId, base, docCache]);

  useEffect(() => {
    if (readerMode !== 'original' || originalSubTab !== 'txt' || !activeSummary || rawTxtCache[activeSummary.id]) {
      return;
    }
    fetch(`${base}${activeSummary.archived_txt_path}`)
      .then((r) => (r.ok ? r.text() : Promise.resolve('')))
      .then((txt) => {
        setRawTxtCache((prev) => ({ ...prev, [activeSummary.id]: txt }));
      })
      .catch(() => {});
  }, [readerMode, originalSubTab, activeSummary, base, rawTxtCache]);

  const pdfUrl = activeSummary ? `${base}${activeSummary.archived_pdf_path}` : '';

  return (
    <div className="space-y-6">
      {/* 顶部分类过滤条与模块定位说明 */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-[#E4E1D8] bg-white px-6 py-5 sm:flex-row sm:items-center dark:border-slate-800 dark:bg-[#151B23]">
        <div className="flex flex-wrap items-center gap-2">
          {DOC_CATEGORY_TABS.map((tab) => {
            const active = categoryFilter === tab.id;
            const count =
              tab.id === 'all' ? allDocs.length : allDocs.filter((d) => d.category === tab.id).length;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setCategoryFilter(tab.id);
                  const firstInCat =
                    tab.id === 'all' ? allDocs[0] : allDocs.find((d) => d.category === tab.id);
                  if (firstInCat && firstInCat.id !== activeDocId) {
                    onSelectDocId(firstInCat.id);
                  }
                }}
                className={`rounded-xl px-3.5 py-2 text-[14.5px] font-medium transition whitespace-nowrap ${
                  active
                    ? 'bg-brand-700 text-white shadow-sm dark:bg-sky-600'
                    : 'bg-[#F5F3EE] text-stone-700 hover:bg-stone-200/70 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'
                }`}
              >
                {tab.label} <span className="ml-1 font-mono text-[13px] opacity-85">({count})</span>
              </button>
            );
          })}
        </div>

        <button
          type="button"
          onClick={onNavigatePortals}
          className="inline-flex items-center gap-1.5 text-[14px] font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
        >
          <Layers className="h-4 w-4" />
          <span>切换至六大外部官方源目录 →</span>
        </button>
      </div>

      {/* 主体双栏阅读器：左侧文件目录树 (340px) + 右侧精装阅读纸面 */}
      <div className="grid grid-cols-1 gap-7 lg:grid-cols-12 items-start">
        {/* 左侧元文件目录 */}
        <aside className="lg:col-span-4 xl:col-span-3 space-y-2.5 lg:sticky lg:top-20">
          {filteredDocs.map((doc) => {
            const isSelected = doc.id === activeDocId;
            return (
              <button
                key={doc.id}
                type="button"
                onClick={() => onSelectDocId(doc.id)}
                className={`w-full rounded-xl border p-4 text-left transition ${
                  isSelected
                    ? 'border-brand-700 bg-white shadow-sm ring-1 ring-brand-700/20 dark:border-sky-500 dark:bg-[#18202B]'
                    : 'border-[#E6E3DA] bg-[#FCFBF9] hover:border-stone-300 hover:bg-white dark:border-slate-800 dark:bg-[#12171F] dark:hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="rounded-md bg-stone-100 px-2 py-0.5 text-[13px] font-medium text-stone-600 whitespace-nowrap dark:bg-slate-800 dark:text-slate-300">
                    {doc.category_label}
                  </span>
                  {doc.diff_count > 0 && (
                    <span className="inline-flex items-center gap-1 font-mono text-[13px] font-semibold text-emerald-800 whitespace-nowrap dark:text-emerald-400">
                      <FileDiff className="h-3.5 w-3.5" />
                      {doc.diff_count} 处修订
                    </span>
                  )}
                </div>
                <div
                  className={`mt-2 text-[15px] font-bold leading-snug ${
                    isSelected ? 'text-brand-800 dark:text-sky-300' : 'text-stone-900 dark:text-slate-100'
                  }`}
                >
                  {doc.zh_title}
                </div>
                <div className="mt-1.5 truncate font-mono text-[13px] text-stone-500 dark:text-slate-400">
                  {doc.version_tag}
                </div>
              </button>
            );
          })}
        </aside>

        {/* 右侧文档阅读主画布 */}
        <div className="lg:col-span-8 xl:col-span-9 rounded-2xl border border-[#E4E1D8] bg-white p-6 sm:p-9 shadow-[0_1px_4px_rgba(15,23,42,0.03)] dark:border-slate-800 dark:bg-[#151B23]">
          {!activeSummary ? (
            <div className="py-16 text-center text-[15.5px] text-stone-500">请选择左侧任意官方文件开始阅读</div>
          ) : (
            <div className="space-y-7">
              {/* 文档溯源头部 */}
              <header className="border-b border-[#ECE9E0] pb-6 space-y-4 dark:border-slate-800">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <span className="rounded-md bg-brand-50 px-2.5 py-1 text-[13px] font-semibold text-brand-800 whitespace-nowrap dark:bg-sky-950/70 dark:text-sky-300">
                      {activeSummary.category_label}
                    </span>
                    <span className="inline-flex items-center gap-1.5 rounded-md bg-stone-100 px-2.5 py-1 text-[13px] font-medium text-stone-700 whitespace-nowrap dark:bg-slate-800 dark:text-slate-300">
                      <ShieldCheck className="h-3.5 w-3.5 text-emerald-700 dark:text-emerald-400" />
                      {activeSummary.fetch_mode_label}
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-3 text-[13.5px]">
                    <a
                      href={activeSummary.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                    >
                      <span>原始官网出处</span>
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                    {activeSummary.statutory_url && activeSummary.statutory_url !== activeSummary.official_url && (
                      <a
                        href={activeSummary.statutory_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 font-medium text-stone-600 hover:text-stone-900 hover:underline whitespace-nowrap dark:text-slate-400 dark:hover:text-white"
                      >
                        <span>法典/附表直链</span>
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    )}
                    <a
                      href={pdfUrl}
                      download
                      className="inline-flex items-center gap-1 font-medium text-stone-600 hover:text-stone-900 hover:underline whitespace-nowrap dark:text-slate-400 dark:hover:text-white"
                    >
                      <Download className="h-3.5 w-3.5" />
                      <span>下载存档 PDF</span>
                    </a>
                  </div>
                </div>

                <div>
                  <h1 className="text-2xl font-bold leading-snug text-stone-900 sm:text-[26px] dark:text-white">
                    {activeSummary.zh_title}
                  </h1>
                  <p className="mt-1.5 font-mono text-[14.5px] text-stone-500 dark:text-slate-400">
                    {activeSummary.de_title}
                  </p>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 text-[13.5px] text-stone-500 dark:text-slate-400">
                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
                    <span>发布机构：{activeSummary.issuing_authority}</span>
                    <span className="font-mono tabular-nums whitespace-nowrap">
                      核验时间：{activeSummary.last_verified_at.slice(0, 10)}
                    </span>
                    <span className="font-mono tabular-nums whitespace-nowrap">
                      SHA-256：{activeSummary.content_hash}
                    </span>
                  </div>

                  <button
                    type="button"
                    onClick={() => onJumpToArchive(activeSummary.id)}
                    className="inline-flex items-center gap-1.5 font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                  >
                    <History className="h-4 w-4" />
                    <span>回溯此文件历次版本快照 →</span>
                  </button>
                </div>

                {/* 三视图模式切换栏（突出 Inline Diff 高亮开关） */}
                <div className="flex flex-wrap items-center gap-2.5 pt-2">
                  <button
                    type="button"
                    onClick={() => setReaderMode('bilingual')}
                    className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-[14.5px] font-semibold transition whitespace-nowrap ${
                      readerMode === 'bilingual'
                        ? 'bg-stone-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-[#F5F3EE] text-stone-700 hover:bg-stone-200/70 dark:bg-slate-800 dark:text-slate-300'
                    }`}
                  >
                    <BookOpen className="h-4 w-4" />
                    <span>双语结构化精读</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setReaderMode('diff')}
                    className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-[14.5px] font-semibold transition whitespace-nowrap ${
                      readerMode === 'diff'
                        ? 'bg-emerald-800 text-white shadow-sm dark:bg-emerald-600'
                        : 'border border-emerald-300 bg-emerald-50/70 text-emerald-950 hover:bg-emerald-100 dark:border-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300'
                    }`}
                  >
                    <FileDiff className="h-4 w-4" />
                    <span>查看改动（Diff 红绿高亮 · {activeSummary.diff_count} 处）</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setReaderMode('original')}
                    className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-[14.5px] font-semibold transition whitespace-nowrap ${
                      readerMode === 'original'
                        ? 'bg-stone-900 text-white dark:bg-white dark:text-slate-900'
                        : 'bg-[#F5F3EE] text-stone-700 hover:bg-stone-200/70 dark:bg-slate-800 dark:text-slate-300'
                    }`}
                  >
                    <FileText className="h-4 w-4" />
                    <span>存档原件预览（PDF / 原文）</span>
                  </button>
                </div>
              </header>

              {loadingDoc && !fullDoc ? (
                <div className="py-12 text-center text-[15.5px] text-stone-500">正在加载元文件结构化章节...</div>
              ) : fullDoc ? (
                <>
                  {/* 顶部关键红线与核心数值卡片矩阵 */}
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    {fullDoc.key_metrics.map((metric) => (
                      <div
                        key={metric.label}
                        className="rounded-xl border border-[#E8E5DC] bg-[#FAF9F6] p-4 sm:p-5 dark:border-slate-800 dark:bg-[#10151C]"
                      >
                        <div className="text-[13.5px] font-medium text-stone-500 dark:text-slate-400">
                          {metric.label}
                        </div>
                        <div
                          className={`mt-1 font-mono text-xl font-bold tabular-nums ${
                            metric.tone === 'warn'
                              ? 'text-amber-800 dark:text-amber-300'
                              : metric.tone === 'safe'
                                ? 'text-emerald-800 dark:text-emerald-400'
                                : 'text-brand-800 dark:text-sky-300'
                          }`}
                        >
                          {metric.value}
                        </div>
                        <div className="mt-1 text-[13.5px] text-stone-600 dark:text-slate-300">{metric.sub}</div>
                      </div>
                    ))}
                  </div>

                  {/* 本次更新要点卡（常驻提示，支持一键切换 Diff 模式） */}
                  <div className="rounded-xl border border-amber-200/90 bg-amber-50/55 p-5 dark:border-amber-900/60 dark:bg-amber-950/25">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2 text-[14px] font-bold text-amber-950 dark:text-amber-200">
                        <span>📌 本次修订要点卡</span>
                        <span className="font-mono text-[13px] font-normal text-amber-800 dark:text-amber-300">
                          ({fullDoc.update_summary.previous_version_date} → {fullDoc.update_summary.updated_at})
                        </span>
                      </div>
                      {readerMode !== 'diff' && (
                        <button
                          type="button"
                          onClick={() => setReaderMode('diff')}
                          className="text-[13.5px] font-semibold text-emerald-800 hover:underline whitespace-nowrap dark:text-emerald-400"
                        >
                          展开红绿条文对比 →
                        </button>
                      )}
                    </div>
                    <p className="mt-2 text-[15.5px] font-semibold text-stone-900 dark:text-slate-100">
                      {fullDoc.update_summary.zh_headline}
                    </p>
                    <ul className="mt-2.5 space-y-1.5 text-[14.5px] leading-relaxed text-stone-700 dark:text-slate-300">
                      {fullDoc.update_summary.zh_impact_points.map((pt, idx) => (
                        <li key={idx}>• {pt}</li>
                      ))}
                    </ul>
                  </div>

                  {/* 视图 1：双语结构化精读模式 */}
                  {readerMode === 'bilingual' && (
                    <div className="space-y-8 prose-editorial">
                      {/* 章节锚点快速导航 */}
                      <nav
                        aria-label="文档章节目录"
                        className="flex flex-wrap items-center gap-2 rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] px-4 py-3 text-[14px] dark:border-slate-800 dark:bg-[#10151C]"
                      >
                        <span className="font-semibold text-stone-500 whitespace-nowrap dark:text-slate-400">
                          章节锚点：
                        </span>
                        {fullDoc.sections.map((sec) => (
                          <a
                            key={sec.id}
                            href={`#${sec.id}`}
                            className="rounded-lg px-2.5 py-1 font-medium text-brand-700 hover:bg-brand-50 dark:text-sky-400 dark:hover:bg-slate-800"
                          >
                            {sec.zh_heading.split('：')[0]}
                          </a>
                        ))}
                      </nav>

                      {/* 交互式执行核对清单 Checklist */}
                      {fullDoc.checklist.length > 0 && (
                        <section className="rounded-xl border border-[#E6E3DA] bg-[#FCFBF9] p-6 dark:border-slate-800 dark:bg-[#10151C]">
                          <div className="flex items-center justify-between gap-2">
                            <h3 className="text-[16.5px] font-bold text-stone-900 dark:text-white">
                              DIY 材料与实操核对清单（自动本地保存进度）
                            </h3>
                            <span className="font-mono text-[13.5px] text-stone-500 tabular-nums whitespace-nowrap">
                              已勾选 {fullDoc.checklist.filter((c) => checkedItems.has(c.id)).length} /{' '}
                              {fullDoc.checklist.length}
                            </span>
                          </div>
                          <div className="mt-4 space-y-3">
                            {fullDoc.checklist.map((item) => {
                              const done = checkedItems.has(item.id);
                              return (
                                <button
                                  key={item.id}
                                  type="button"
                                  onClick={() => onToggleChecklistItem(item.id)}
                                  className="flex w-full items-start gap-3 text-left text-[15px] leading-relaxed group"
                                >
                                  {done ? (
                                    <CheckSquare className="mt-1 h-5 w-5 shrink-0 text-emerald-700 dark:text-emerald-400" />
                                  ) : (
                                    <Square className="mt-1 h-5 w-5 shrink-0 text-stone-400 group-hover:text-brand-700" />
                                  )}
                                  <span
                                    className={
                                      done
                                        ? 'text-stone-400 line-through dark:text-slate-500'
                                        : 'text-stone-800 dark:text-slate-200'
                                    }
                                  >
                                    {item.text}
                                  </span>
                                </button>
                              );
                            })}
                          </div>
                        </section>
                      )}

                      {/* 逐节德中双语对照正文 */}
                      {fullDoc.sections.map((sec) => (
                        <section
                          key={sec.id}
                          id={sec.id}
                          className="scroll-mt-24 space-y-4 border-t border-[#ECE9E0] pt-7 first:border-t-0 first:pt-2 dark:border-slate-800"
                        >
                          <div>
                            <h2 className="text-xl font-bold text-stone-900 dark:text-white">{sec.zh_heading}</h2>
                            <div className="mt-1 font-mono text-[14px] text-stone-500 dark:text-slate-400">
                              {sec.de_heading}
                            </div>
                          </div>

                          <p className="text-[16px] leading-relaxed text-stone-700 dark:text-slate-200">
                            {sec.zh_digest}
                          </p>

                          <ul className="space-y-2.5 pl-1 text-[15.5px] leading-relaxed text-stone-800 dark:text-slate-200">
                            {sec.zh_bullets.map((b, i) => (
                              <li key={i} className="flex items-start gap-2.5">
                                <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-700 dark:bg-sky-400" />
                                <span>{b}</span>
                              </li>
                            ))}
                          </ul>

                          {/* 可选结构化薪资/条件对比表 */}
                          {sec.table_data && (
                            <div className="overflow-x-auto rounded-xl border border-[#E4E1D8] dark:border-slate-800">
                              <table className="w-full text-left text-[14.5px]">
                                <thead className="bg-[#F5F3EE] text-stone-700 dark:bg-slate-800/90 dark:text-slate-200">
                                  <tr>
                                    {sec.table_data.headers.map((h) => (
                                      <th key={h} className="px-4 py-3 font-semibold whitespace-nowrap">
                                        {h}
                                      </th>
                                    ))}
                                  </tr>
                                </thead>
                                <tbody className="divide-y divide-[#ECE9E0] bg-white dark:divide-slate-800 dark:bg-[#141A22]">
                                  {sec.table_data.rows.map((r, rIdx) => (
                                    <tr key={rIdx}>
                                      {r.map((cell, cIdx) => (
                                        <td
                                          key={cIdx}
                                          className={`px-4 py-3 tabular-nums ${
                                            cIdx === 0
                                              ? 'font-semibold text-stone-900 dark:text-white'
                                              : 'text-stone-700 dark:text-slate-300'
                                          }`}
                                        >
                                          {cell}
                                        </td>
                                      ))}
                                    </tr>
                                  ))}
                                </tbody>
                              </table>
                            </div>
                          )}

                          {/* 原始德语权威法条 / 原文对照盒 */}
                          <div className="rounded-xl border border-[#E6E3DA] bg-[#F8F7F3] p-5 dark:border-slate-800 dark:bg-[#0F141B]">
                            <div className="mb-2 text-[13px] font-semibold uppercase tracking-wider text-stone-500 dark:text-slate-400">
                              Originalwortlaut / 官方德语原文条文核对
                            </div>
                            <pre className="whitespace-pre-wrap font-mono text-[14px] leading-relaxed text-stone-800 dark:text-slate-300">
                              {sec.de_verbatim}
                            </pre>
                          </div>
                        </section>
                      ))}
                    </div>
                  )}

                  {/* 视图 2：内联红绿 Diff 高亮改动视图（Core Upgrade 1 核心亮点） */}
                  {readerMode === 'diff' && (
                    <div className="space-y-6">
                      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] px-5 py-3.5 text-[14px] dark:border-slate-800 dark:bg-[#10151C]">
                        <div className="flex flex-wrap items-center gap-4">
                          <span className="inline-flex items-center gap-1.5 font-medium text-rose-800 dark:text-rose-300">
                            <span className="inline-block h-3 w-3 rounded-sm bg-rose-200 border border-rose-400" />
                            红色删除线 = 旧版失效条文 / 旧金额
                          </span>
                          <span className="inline-flex items-center gap-1.5 font-medium text-emerald-900 dark:text-emerald-300">
                            <span className="inline-block h-3 w-3 rounded-sm bg-emerald-200 border border-emerald-500" />
                            绿色高亮块 = 现行生效条文 / 新金额
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={() => onJumpToArchive(fullDoc.id)}
                          className="font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                        >
                          任意历史日期逐行对比 →
                        </button>
                      </div>

                      {fullDoc.diff_blocks.map((block, idx) => (
                        <div
                          key={idx}
                          className="overflow-hidden rounded-xl border border-[#E4E1D8] bg-white dark:border-slate-800 dark:bg-[#121720]"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#ECE9E0] bg-[#FAF9F6] px-5 py-3.5 dark:border-slate-800 dark:bg-[#171E28]">
                            <h3 className="text-[16px] font-bold text-stone-900 dark:text-white">
                              {block.section_title}
                            </h3>
                            {block.impact_tag && (
                              <span className="rounded-md bg-stone-900 px-2.5 py-0.5 text-[13px] font-semibold text-white whitespace-nowrap dark:bg-sky-600">
                                {block.impact_tag}
                              </span>
                            )}
                          </div>

                          <div className="p-5 space-y-4">
                            {/* 中文实质差异对比 */}
                            <div className="space-y-2.5">
                              <div className="text-[13px] font-semibold text-stone-500 dark:text-slate-400">
                                中文政策口径与数值变化：
                              </div>
                              {block.old_zh && block.change_type !== 'unchanged' && (
                                <div className="rounded-lg border border-rose-200 bg-rose-50/85 px-4 py-3 text-[15px] leading-relaxed text-rose-950 dark:border-rose-900/70 dark:bg-rose-950/40 dark:text-rose-200">
                                  <span className="mr-2 font-mono font-bold">− 旧版</span>
                                  <span className="line-through decoration-rose-500/80">{block.old_zh}</span>
                                </div>
                              )}
                              {block.new_zh && (
                                <div
                                  className={`rounded-lg border px-4 py-3 text-[15px] leading-relaxed ${
                                    block.change_type === 'unchanged'
                                      ? 'border-stone-200 bg-stone-50 text-stone-700 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300'
                                      : 'border-emerald-300 bg-emerald-50/90 font-medium text-emerald-950 dark:border-emerald-800/80 dark:bg-emerald-950/45 dark:text-emerald-200'
                                  }`}
                                >
                                  <span className="mr-2 font-mono font-bold">
                                    {block.change_type === 'unchanged' ? '= 维持不变' : '+ 现行新版'}
                                  </span>
                                  <span>{block.new_zh}</span>
                                </div>
                              )}
                            </div>

                            {/* 德语原文红绿 Diff 对照 */}
                            <div className="space-y-2 pt-1">
                              <div className="text-[13px] font-semibold text-stone-500 dark:text-slate-400">
                                德语官方原文条文 Diff（Originalwortlaut）：
                              </div>
                              <div className="rounded-lg border border-[#E6E3DA] overflow-hidden font-mono text-[14px] leading-relaxed dark:border-slate-800">
                                {block.old_de && block.change_type !== 'unchanged' && (
                                  <div className="border-b border-rose-200/70 bg-rose-50/75 px-4 py-2.5 text-rose-900 dark:border-rose-900/50 dark:bg-rose-950/35 dark:text-rose-200">
                                    <span className="mr-2 select-none font-bold">−</span>
                                    <span className="line-through">{block.old_de}</span>
                                  </div>
                                )}
                                {block.new_de && (
                                  <div
                                    className={`px-4 py-2.5 ${
                                      block.change_type === 'unchanged'
                                        ? 'bg-stone-50 text-stone-700 dark:bg-slate-900 dark:text-slate-300'
                                        : 'bg-emerald-50/85 text-emerald-950 dark:bg-emerald-950/40 dark:text-emerald-200'
                                    }`}
                                  >
                                    <span className="mr-2 select-none font-bold">
                                      {block.change_type === 'unchanged' ? ' ' : '+'}
                                    </span>
                                    <span>{block.new_de}</span>
                                  </div>
                                )}
                              </div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* 视图 3：站内存档原件预览（PDF 原生嵌入 + 纯文本快照切换） */}
                  {readerMode === 'original' && (
                    <div className="space-y-4">
                      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] px-5 py-3.5 dark:border-slate-800 dark:bg-[#10151C]">
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => setOriginalSubTab('pdf')}
                            className={`rounded-lg px-3 py-1.5 text-[14px] font-semibold transition ${
                              originalSubTab === 'pdf'
                                ? 'bg-brand-700 text-white dark:bg-sky-600'
                                : 'text-stone-700 hover:bg-stone-200/70 dark:text-slate-300'
                            }`}
                          >
                            站内 PDF 存档预览
                          </button>
                          <button
                            type="button"
                            onClick={() => setOriginalSubTab('txt')}
                            className={`rounded-lg px-3 py-1.5 text-[14px] font-semibold transition ${
                              originalSubTab === 'txt'
                                ? 'bg-brand-700 text-white dark:bg-sky-600'
                                : 'text-stone-700 hover:bg-stone-200/70 dark:text-slate-300'
                            }`}
                          >
                            纯文本原文快照 (.txt)
                          </button>
                        </div>

                        <div className="flex items-center gap-4 text-[14px]">
                          <a
                            href={pdfUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline dark:text-sky-400"
                          >
                            <span>独立窗口打开 PDF</span>
                            <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                          <a
                            href={pdfUrl}
                            download
                            className="inline-flex items-center gap-1 font-semibold text-stone-700 hover:underline dark:text-slate-300"
                          >
                            <Download className="h-4 w-4" />
                            <span>下载本地备份</span>
                          </a>
                        </div>
                      </div>

                      {originalSubTab === 'pdf' ? (
                        <div className="overflow-hidden rounded-xl border border-[#DCD8CE] bg-stone-100 dark:border-slate-700 dark:bg-slate-900">
                          <iframe
                            title={`${fullDoc.zh_title} PDF 原件预览`}
                            src={pdfUrl}
                            className="h-[720px] w-full"
                          />
                        </div>
                      ) : (
                        <pre className="max-h-[720px] overflow-auto rounded-xl border border-[#E4E1D8] bg-[#F8F7F3] p-6 font-mono text-[14.5px] leading-relaxed text-stone-800 whitespace-pre-wrap dark:border-slate-800 dark:bg-[#0F141B] dark:text-slate-200">
                          {rawTxtCache[activeSummary.id] || '正在读取存档纯文本快照...'}
                        </pre>
                      )}
                    </div>
                  )}
                </>
              ) : null}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
