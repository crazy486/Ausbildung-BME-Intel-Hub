import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  BookOpenCheck,
  Briefcase,
  Compass,
  FolderKanban,
  History,
  LayoutDashboard,
  Menu,
  Moon,
  RefreshCw,
  Sun,
  X,
} from 'lucide-react';
import {
  ArchiveIndexPayload,
  CrmItem,
  DocsIndexPayload,
  JobDetailRecord,
  JobItem,
  JobsPayload,
  PolicyPayload,
  ResourcesPayload,
  ViewTab,
} from './types/intel';
import { calculateTimelineMetrics } from './utils/timeline';
import { buildJobGeminiPrompt } from './utils/prompts';
import {
  createCrmItemFromJob,
  loadCrmItems,
  loadDocChecklistIds,
  loadPrepStartDate,
  loadThemeMode,
  saveCrmItems,
  saveDocChecklistIds,
  savePrepStartDate,
  saveThemeMode,
} from './utils/storage';
import { OverviewCockpitView } from './components/OverviewCockpitView';
import { DocumentHubView } from './components/DocumentHubView';
import { PolicyArchiveView } from './components/PolicyArchiveView';
import { JobRadarView } from './components/JobRadarView';
import { OfficialPortalsView } from './components/OfficialPortalsView';
import { JobDetailDrawer } from './components/JobDetailDrawer';
import { CrmTrackerView } from './components/CrmTrackerView';
import { PromptModal } from './components/PromptModal';

interface NavModule {
  id: ViewTab;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const PRIMARY_NAV_MODULES: NavModule[] = [
  { id: 'overview', label: '总览驾驶舱', icon: LayoutDashboard },
  { id: 'docs', label: '官方文件库', icon: BookOpenCheck },
  { id: 'archive', label: '政策历史档案', icon: History },
  { id: 'jobs', label: 'BME 岗位雷达', icon: Briefcase },
  { id: 'portals', label: '官方源门户', icon: Compass },
];

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ViewTab>('overview');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [themeMode, setThemeMode] = useState<'light' | 'dark'>(() => loadThemeMode());

  // 静态核心数据源状态
  const [docsIndex, setDocsIndex] = useState<DocsIndexPayload | null>(null);
  const [archiveIndex, setArchiveIndex] = useState<ArchiveIndexPayload | null>(null);
  const [resourcesData, setResourcesData] = useState<ResourcesPayload | null>(null);
  const [jobsData, setJobsData] = useState<JobsPayload | null>(null);
  const [policyData, setPolicyData] = useState<PolicyPayload | null>(null);
  const [briefingMarkdown, setBriefingMarkdown] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // 文件库与历史档案馆选中态
  const [selectedDocId, setSelectedDocId] = useState<string>('diplo-china-16a');
  const [docInitialDiffMode, setDocInitialDiffMode] = useState<boolean>(false);
  const [selectedArchiveSourceId, setSelectedArchiveSourceId] = useState<string>('diplo-china-16a');

  // 岗位详情抽屉与按需分片缓存
  const [drawerJob, setDrawerJob] = useState<JobItem | null>(null);
  const [shardCache, setShardCache] = useState<Record<string, Record<string, JobDetailRecord>>>({});
  const [loadingShard, setLoadingShard] = useState<boolean>(false);

  // 本地持久化状态
  const [prepStartDate, setPrepStartDate] = useState<string>(() => loadPrepStartDate());
  const [checkedDocItems, setCheckedDocItems] = useState<string[]>(() => loadDocChecklistIds());
  const [crmItems, setCrmItems] = useState<CrmItem[]>(() => loadCrmItems());
  const [crmOpen, setCrmOpen] = useState<boolean>(false);

  // Gemini Prompt 弹窗与全局 Toast
  const [promptTarget, setPromptTarget] = useState<{
    job: JobItem;
    detail?: JobDetailRecord | null;
  } | null>(null);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  // 应用深浅色主题至根节点
  useEffect(() => {
    const root = document.documentElement;
    if (themeMode === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
    saveThemeMode(themeMode);
  }, [themeMode]);

  const showToast = useCallback((msg: string) => {
    setToastMsg(msg);
  }, []);

  useEffect(() => {
    if (!toastMsg) return;
    const timer = window.setTimeout(() => setToastMsg(null), 3500);
    return () => window.clearTimeout(timer);
  }, [toastMsg]);

  const fetchAllStaticIntel = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    const base = import.meta.env.BASE_URL || './';
    const cb = `?t=${Date.now()}`;

    try {
      const [docsResp, archResp, resResp, jobsResp, polResp, mdResp] = await Promise.all([
        fetch(`${base}docs/index.json${cb}`),
        fetch(`${base}archive/policies/index.json${cb}`),
        fetch(`${base}data/resources.json${cb}`),
        fetch(`${base}data/jobs.json${cb}`),
        fetch(`${base}data/policy_updates.json${cb}`),
        fetch(`${base}exports/latest_briefing.md${cb}`),
      ]);

      if (!docsResp.ok || !archResp.ok || !resResp.ok || !jobsResp.ok || !polResp.ok) {
        throw new Error('部分静态 JSON 情报数据加载失败，请确认 public/ 数据已完整构建。');
      }

      const [docsJson, archJson, resJson, jobsJson, polJson, mdText] = await Promise.all([
        docsResp.json() as Promise<DocsIndexPayload>,
        archResp.json() as Promise<ArchiveIndexPayload>,
        resResp.json() as Promise<ResourcesPayload>,
        jobsResp.json() as Promise<JobsPayload>,
        polResp.json() as Promise<PolicyPayload>,
        mdResp.ok ? mdResp.text() : Promise.resolve(''),
      ]);

      setDocsIndex(docsJson);
      setArchiveIndex(archJson);
      setResourcesData(resJson);
      setJobsData(jobsJson);
      setPolicyData(polJson);
      setBriefingMarkdown(mdText);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : '读取静态情报数据异常');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchAllStaticIntel();
  }, [fetchAllStaticIntel]);

  // 按需加载岗位详情分片 `public/data/jobs_details/shard_x.json`
  useEffect(() => {
    if (!drawerJob) return;
    const shardName = drawerJob.detail_shard;
    if (!shardName || shardCache[shardName]) return;

    let cancelled = false;
    const base = import.meta.env.BASE_URL || './';
    setLoadingShard(true);

    fetch(`${base}data/jobs_details/${shardName}.json`)
      .then((r) => {
        if (!r.ok) throw new Error('分片加载失败');
        return r.json() as Promise<Record<string, JobDetailRecord>>;
      })
      .then((shardMap) => {
        if (!cancelled) {
          setShardCache((prev) => ({ ...prev, [shardName]: shardMap }));
        }
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) setLoadingShard(false);
      });

    return () => {
      cancelled = true;
    };
  }, [drawerJob, shardCache]);

  const activeDrawerDetail: JobDetailRecord | null = useMemo(() => {
    if (!drawerJob) return null;
    const shardMap = shardCache[drawerJob.detail_shard];
    return shardMap?.[drawerJob.id] ?? null;
  }, [drawerJob, shardCache]);

  const timeline = useMemo(() => calculateTimelineMetrics(prepStartDate), [prepStartDate]);

  const handleChangeStartDate = (newDate: string) => {
    setPrepStartDate(newDate);
    savePrepStartDate(newDate);
    showToast(`已更新 18 个月备战启动日为 ${newDate}，B1/B2 倒计时已同步刷新`);
  };

  // 文档 Checklist 勾选持久化
  const checkedDocSet = useMemo(() => new Set(checkedDocItems), [checkedDocItems]);
  const handleToggleChecklistItem = (itemId: string) => {
    const next = checkedDocSet.has(itemId)
      ? checkedDocItems.filter((x) => x !== itemId)
      : [...checkedDocItems, itemId];
    setCheckedDocItems(next);
    saveDocChecklistIds(next);
  };

  // 跨模块精准跳转
  const switchTab = (tab: ViewTab) => {
    setActiveTab(tab);
    setMobileMenuOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleOpenDoc = (docId: string, openInDiffMode = false) => {
    setSelectedDocId(docId);
    setDocInitialDiffMode(openInDiffMode);
    setActiveTab('docs');
    setMobileMenuOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleJumpToArchive = (sourceId: string) => {
    setSelectedArchiveSourceId(sourceId);
    setActiveTab('archive');
    setMobileMenuOpen(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  // CRM 状态与回调
  const trackedJobIds = useMemo(() => new Set(crmItems.map((i) => i.jobId)), [crmItems]);

  const handleAddToCrm = (job: JobItem) => {
    if (trackedJobIds.has(job.id)) {
      setCrmOpen(true);
      return;
    }
    const newItem = createCrmItemFromJob(job);
    const next = [newItem, ...crmItems];
    setCrmItems(next);
    saveCrmItems(next);
    showToast(`已将「${job.employer_zh} · ${job.category}」加入投递追踪表`);
  };

  const handleUpdateCrmItem = (id: string, patch: Partial<CrmItem>) => {
    const next = crmItems.map((item) => (item.id === id ? { ...item, ...patch } : item));
    setCrmItems(next);
    saveCrmItems(next);
  };

  const handleDeleteCrmItem = (id: string) => {
    const next = crmItems.filter((item) => item.id !== id);
    setCrmItems(next);
    saveCrmItems(next);
    showToast('已从本地投递追踪表移除该记录');
  };

  const handleAddManualCrmItem = (item: CrmItem) => {
    const next = [item, ...crmItems];
    setCrmItems(next);
    saveCrmItems(next);
  };

  const handleImportCrmItems = (imported: CrmItem[]) => {
    const map = new Map<string, CrmItem>();
    crmItems.forEach((existing) => map.set(existing.id, existing));
    imported.forEach((inc) => map.set(inc.id, inc));
    const merged = Array.from(map.values());
    setCrmItems(merged);
    saveCrmItems(merged);
  };

  // 一键复制岗位 Prompt
  const handleQuickCopyJobPrompt = async (job: JobItem, detail?: JobDetailRecord | null) => {
    const resolvedDetail = detail ?? shardCache[job.detail_shard]?.[job.id] ?? null;
    const prompt = buildJobGeminiPrompt(job, timeline, 'full_bundle', resolvedDetail);
    try {
      await navigator.clipboard.writeText(prompt);
      showToast(`已复制「${job.employer_zh}」定制德语动机信与面试 Prompt`);
    } catch {
      setPromptTarget({ job, detail: resolvedDetail });
    }
  };

  const activeJobsCount =
    jobsData?.meta.active_count ?? (jobsData?.jobs ?? []).filter((j) => j.status !== 'expired').length;

  const getModuleBadge = (tab: ViewTab): number | null => {
    if (tab === 'docs') return docsIndex?.meta.total_documents ?? 8;
    if (tab === 'jobs') return activeJobsCount > 0 ? activeJobsCount : null;
    if (tab === 'archive') return archiveIndex?.meta.total_snapshots ?? null;
    return null;
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* 顶部清爽通栏导航（精炼 5 大一级核心模块 + 右侧工具区，完美适配 1280px 与 1440px） */}
      <header className="sticky top-0 z-40 border-b border-[#E4E1D8] bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/85 dark:border-slate-800 dark:bg-[#11161D]/90">
        <div className="mx-auto flex h-16 max-w-workbench items-center justify-between gap-2 px-4 sm:px-6 xl:px-10">
          {/* 左侧品牌标识 */}
          <div className="flex items-center gap-2.5 shrink-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              className="rounded-xl border border-stone-200 p-2 text-stone-700 lg:hidden dark:border-slate-700 dark:text-slate-200"
              aria-label="展开导航菜单"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>

            <button
              type="button"
              onClick={() => switchTab('overview')}
              className="flex items-center gap-2.5 text-left"
            >
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-700 text-white shadow-sm dark:bg-sky-600">
                <Activity className="h-4.5 w-4.5" />
              </div>
              <div>
                <div className="flex items-center gap-1.5 text-[15px] font-bold tracking-tight text-stone-900 whitespace-nowrap dark:text-white">
                  <span>Ausbildung-BME-Hub</span>
                  <span className="rounded bg-brand-50 px-1.5 py-0.2 font-mono text-[12px] font-bold text-brand-700 dark:bg-sky-950 dark:text-sky-300">
                    2.0
                  </span>
                </div>
                <div className="hidden text-[12px] text-stone-500 2xl:block whitespace-nowrap dark:text-slate-400">
                  生医工留德双元制一手元文件与岗位研究台
                </div>
              </div>
            </button>
          </div>

          {/* 中部：五大核心模块水平导航 */}
          <nav className="hidden items-center gap-0.5 xl:gap-1 lg:flex" aria-label="一级模块导航">
            {PRIMARY_NAV_MODULES.map((mod) => {
              const Icon = mod.icon;
              const active = activeTab === mod.id;
              const badge = getModuleBadge(mod.id);
              return (
                <button
                  key={mod.id}
                  type="button"
                  onClick={() => {
                    if (mod.id === 'docs') setDocInitialDiffMode(false);
                    switchTab(mod.id);
                  }}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-2.5 xl:px-3.5 py-2 text-[14px] xl:text-[14.5px] font-semibold transition whitespace-nowrap ${
                    active
                      ? 'bg-stone-900 text-white shadow-sm dark:bg-white dark:text-slate-950'
                      : 'text-stone-700 hover:bg-[#F2EFE8] hover:text-stone-950 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{mod.label}</span>
                  {badge !== null && (
                    <span
                      className={`rounded-md px-1.5 py-0.2 font-mono text-[12px] font-bold tabular-nums ${
                        active
                          ? 'bg-white/20 text-white dark:bg-slate-900/15 dark:text-slate-900'
                          : 'bg-stone-200/75 text-stone-700 dark:bg-slate-800 dark:text-slate-300'
                      }`}
                    >
                      {badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* 右侧：投递追踪 CRM 入口 + 深浅色切换 + 刷新 */}
          <div className="flex items-center gap-1.5 xl:gap-2 shrink-0">
            <button
              type="button"
              onClick={() => setCrmOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#D8D4C8] bg-[#FAF9F6] px-2.5 xl:px-3.5 py-2 text-[13.5px] xl:text-[14px] font-semibold text-stone-800 transition hover:bg-stone-100 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
            >
              <FolderKanban className="h-4 w-4 text-brand-700 dark:text-sky-400" />
              <span className="hidden sm:inline">投递追踪</span>
              <span className="rounded-md bg-brand-700 px-1.5 py-0.2 font-mono text-[12px] font-bold text-white tabular-nums dark:bg-sky-600">
                {crmItems.length}
              </span>
            </button>

            <button
              type="button"
              onClick={() => setThemeMode((m) => (m === 'light' ? 'dark' : 'light'))}
              className="rounded-xl border border-[#E4E1D8] p-2 text-stone-600 transition hover:bg-stone-100 hover:text-stone-900 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              title={themeMode === 'light' ? '切换深色阅读模式' : '切换暖白编辑模式'}
              aria-label="切换深浅色主题"
            >
              {themeMode === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>

            <button
              type="button"
              onClick={() => void fetchAllStaticIntel()}
              className="rounded-xl border border-[#E4E1D8] p-2 text-stone-600 transition hover:bg-stone-100 hover:text-stone-900 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              title="刷新静态情报库"
              aria-label="刷新静态情报库"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* 移动端折叠导航菜单 */}
        {mobileMenuOpen && (
          <div className="border-t border-[#ECE9E0] bg-white px-4 py-3 space-y-1 lg:hidden dark:border-slate-800 dark:bg-[#151B23]">
            {PRIMARY_NAV_MODULES.map((mod) => {
              const Icon = mod.icon;
              const active = activeTab === mod.id;
              const badge = getModuleBadge(mod.id);
              return (
                <button
                  key={mod.id}
                  type="button"
                  onClick={() => switchTab(mod.id)}
                  className={`flex w-full items-center justify-between rounded-xl px-4 py-3 text-left text-[15px] font-semibold ${
                    active
                      ? 'bg-stone-900 text-white dark:bg-white dark:text-slate-950'
                      : 'text-stone-700 hover:bg-stone-100 dark:text-slate-200 dark:hover:bg-slate-800'
                  }`}
                >
                  <span className="inline-flex items-center gap-2.5">
                    <Icon className="h-4.5 w-4.5" />
                    <span>{mod.label}</span>
                  </span>
                  {badge !== null && (
                    <span className="font-mono text-[13px] font-bold tabular-nums opacity-85">{badge}</span>
                  )}
                </button>
              );
            })}
          </div>
        )}
      </header>

      {/* 宽屏主工作面（max-w-[1440px] 自适应，释放呼吸感） */}
      <main className="mx-auto w-full max-w-workbench flex-1 px-4 py-7 sm:px-6 lg:px-10">
        {loadError && (
          <div className="mb-6 rounded-xl border border-rose-300 bg-rose-50 px-5 py-4 text-[14.5px] text-rose-900 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200">
            {loadError}
          </div>
        )}

        {activeTab === 'overview' && (
          <OverviewCockpitView
            docsIndex={docsIndex}
            archiveIndex={archiveIndex}
            jobsData={jobsData}
            policyData={policyData}
            briefingMarkdown={briefingMarkdown}
            timeline={timeline}
            crmItems={crmItems}
            onChangeStartDate={handleChangeStartDate}
            onNavigate={switchTab}
            onOpenDoc={handleOpenDoc}
            onSelectJob={(job) => setDrawerJob(job)}
            onToast={showToast}
          />
        )}

        {activeTab === 'docs' && (
          <DocumentHubView
            docsIndex={docsIndex}
            selectedDocId={selectedDocId}
            initialDiffMode={docInitialDiffMode}
            checkedItems={checkedDocSet}
            onSelectDocId={(id) => {
              setSelectedDocId(id);
              setDocInitialDiffMode(false);
            }}
            onToggleChecklistItem={handleToggleChecklistItem}
            onJumpToArchive={handleJumpToArchive}
            onNavigatePortals={() => switchTab('portals')}
          />
        )}

        {activeTab === 'archive' && (
          <PolicyArchiveView
            archiveIndex={archiveIndex}
            selectedSourceId={selectedArchiveSourceId}
            onSelectSourceId={setSelectedArchiveSourceId}
            onOpenInDocHub={handleOpenDoc}
            onToast={showToast}
          />
        )}

        {activeTab === 'jobs' && (
          <JobRadarView
            jobsData={jobsData}
            trackedJobIds={trackedJobIds}
            onSelectJob={(job) => setDrawerJob(job)}
            onAddToCrm={handleAddToCrm}
            onQuickCopyPrompt={(job) => void handleQuickCopyJobPrompt(job)}
            onOpenCrm={() => setCrmOpen(true)}
          />
        )}

        {activeTab === 'portals' && (
          <OfficialPortalsView
            resourcesData={resourcesData}
            onOpenRelatedDoc={(docId) => handleOpenDoc(docId, false)}
          />
        )}
      </main>

      {/* 页脚溯源与零成本声明 */}
      <footer className="border-t border-[#E4E1D8] bg-white/70 py-5 text-[13.5px] text-stone-500 dark:border-slate-800 dark:bg-[#11161D] dark:text-slate-400">
        <div className="mx-auto flex max-w-workbench flex-col justify-between gap-2 px-4 sm:flex-row sm:items-center sm:px-6 lg:px-10">
          <span>
            Ausbildung-BME-Hub v2.0 · 纯 DIY 一手德国官方信源研究台（严禁作商业中介用途）
          </span>
          <span className="font-mono text-[13px] tabular-nums">
            0 服务器成本运行于 GitHub Pages + GitHub Actions · 最近核验:{' '}
            {(policyData?.meta.last_checked_at ?? '').slice(0, 10) || '2026-12-19'}
          </span>
        </div>
      </footer>

      {/* 右侧宽幅岗位完整双语详情抽屉 */}
      <JobDetailDrawer
        job={drawerJob}
        detail={activeDrawerDetail}
        loadingDetail={loadingShard}
        isTracked={drawerJob ? trackedJobIds.has(drawerJob.id) : false}
        redlineBruttoEur={jobsData?.meta.redline_brutto_eur ?? 1048}
        onClose={() => setDrawerJob(null)}
        onAddToCrm={handleAddToCrm}
        onQuickCopyPrompt={(job, det) => void handleQuickCopyJobPrompt(job, det)}
        onOpenPromptModal={(job, det) => setPromptTarget({ job, detail: det })}
        onToast={showToast}
      />

      {/* 右侧本地投递 CRM 工作抽屉 */}
      <CrmTrackerView
        open={crmOpen}
        items={crmItems}
        redlineBruttoEur={policyData?.meta.redline_brutto_eur ?? 1048}
        onClose={() => setCrmOpen(false)}
        onUpdateItem={handleUpdateCrmItem}
        onDeleteItem={handleDeleteCrmItem}
        onAddManualItem={handleAddManualCrmItem}
        onImportItems={handleImportCrmItems}
        onNavigateToJobs={() => switchTab('jobs')}
        onToast={showToast}
      />

      {/* Gemini 4 模式提示词定制弹窗 */}
      <PromptModal
        job={promptTarget?.job ?? null}
        detail={promptTarget?.detail}
        timeline={timeline}
        onClose={() => setPromptTarget(null)}
        onCopied={showToast}
      />

      {/* 全局轻提示 Toast */}
      {toastMsg && (
        <div
          role="status"
          className="fixed bottom-6 right-6 z-[70] max-w-md rounded-xl border border-stone-800 bg-stone-900 px-4 py-3 text-[14px] font-medium text-white shadow-xl dark:border-slate-700 dark:bg-slate-800"
        >
          {toastMsg}
        </div>
      )}
    </div>
  );
};

export default App;
