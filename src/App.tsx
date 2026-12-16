import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  Briefcase,
  Compass,
  FolderKanban,
  LayoutDashboard,
  Menu,
  RefreshCw,
  ShieldCheck,
  X,
} from 'lucide-react';
import {
  CrmItem,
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
  loadPrepStartDate,
  loadReadPolicyIds,
  saveCrmItems,
  savePrepStartDate,
  saveReadPolicyIds,
} from './utils/storage';
import { DashboardBanner } from './components/DashboardBanner';
import { OverviewBriefingView } from './components/OverviewBriefingView';
import { OfficialPortalsView } from './components/OfficialPortalsView';
import { JobRadarView } from './components/JobRadarView';
import { PolicyWatcherView } from './components/PolicyWatcherView';
import { CrmTrackerView } from './components/CrmTrackerView';
import { PromptModal } from './components/PromptModal';

interface NavItem {
  id: ViewTab;
  label: string;
  deSubLabel: string;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_ITEMS: NavItem[] = [
  { id: 'overview', label: '总览与周报', deSubLabel: 'Briefing & Agent', icon: LayoutDashboard },
  { id: 'portals', label: '六大官方门户', deSubLabel: 'Offizielle Portale', icon: Compass },
  { id: 'jobs', label: 'BME 岗位雷达', deSubLabel: 'Ausbildungs-Radar', icon: Briefcase },
  { id: 'policies', label: '政策变动监控', deSubLabel: '§16a & Tarif-Diff', icon: ShieldCheck },
  { id: 'crm', label: '我的投递追踪', deSubLabel: 'Bewerbungs-CRM', icon: FolderKanban },
];

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ViewTab>('overview');
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);

  // 静态情报库数据状态
  const [resourcesData, setResourcesData] = useState<ResourcesPayload | null>(null);
  const [jobsData, setJobsData] = useState<JobsPayload | null>(null);
  const [policyData, setPolicyData] = useState<PolicyPayload | null>(null);
  const [briefingMarkdown, setBriefingMarkdown] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  // 用户本地持久化状态（localStorage）
  const [prepStartDate, setPrepStartDate] = useState<string>(() => loadPrepStartDate());
  const [readPolicyIds, setReadPolicyIds] = useState<string[]>(() => loadReadPolicyIds());
  const [crmItems, setCrmItems] = useState<CrmItem[]>(() => loadCrmItems());

  // 弹窗与全局轻提示
  const [promptModalJob, setPromptModalJob] = useState<JobItem | null>(null);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  const showToast = useCallback((msg: string) => {
    setToastMsg(msg);
  }, []);

  useEffect(() => {
    if (!toastMsg) return;
    const timer = window.setTimeout(() => setToastMsg(null), 3400);
    return () => window.clearTimeout(timer);
  }, [toastMsg]);

  const fetchAllStaticIntel = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    const base = import.meta.env.BASE_URL || './';
    const cacheBuster = `?t=${Date.now()}`;

    try {
      const [resResp, jobsResp, polResp, mdResp] = await Promise.all([
        fetch(`${base}data/resources.json${cacheBuster}`),
        fetch(`${base}data/jobs.json${cacheBuster}`),
        fetch(`${base}data/policy_updates.json${cacheBuster}`),
        fetch(`${base}exports/latest_briefing.md${cacheBuster}`),
      ]);

      if (!resResp.ok || !jobsResp.ok || !polResp.ok) {
        throw new Error('部分静态 JSON 数据加载失败，请检查 public/data/ 目录。');
      }

      const [resJson, jobsJson, polJson, mdText] = await Promise.all([
        resResp.json() as Promise<ResourcesPayload>,
        jobsResp.json() as Promise<JobsPayload>,
        polResp.json() as Promise<PolicyPayload>,
        mdResp.ok ? mdResp.text() : Promise.resolve(''),
      ]);

      setResourcesData(resJson);
      setJobsData(jobsJson);
      setPolicyData(polJson);
      setBriefingMarkdown(mdText);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : '加载静态情报数据异常');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchAllStaticIntel();
  }, [fetchAllStaticIntel]);

  // 18 个月倒计时指标
  const timeline = useMemo(() => calculateTimelineMetrics(prepStartDate), [prepStartDate]);

  const handleChangeStartDate = (newDate: string) => {
    setPrepStartDate(newDate);
    savePrepStartDate(newDate);
    showToast(`已更新 18 个月备战启动日期为 ${newDate}，B1/B2 倒计时已重算`);
  };

  // 政策未读统计
  const readPolicyIdSet = useMemo(() => new Set(readPolicyIds), [readPolicyIds]);
  const unreadPolicyCount = useMemo(() => {
    const updates = policyData?.updates ?? [];
    return updates.filter((u) => !readPolicyIdSet.has(u.id)).length;
  }, [policyData, readPolicyIdSet]);

  const handleMarkPolicyRead = (id: string) => {
    if (readPolicyIdSet.has(id)) return;
    const next = [...readPolicyIds, id];
    setReadPolicyIds(next);
    saveReadPolicyIds(next);
  };

  const handleMarkAllPoliciesRead = () => {
    const allIds = (policyData?.updates ?? []).map((u) => u.id);
    setReadPolicyIds(allIds);
    saveReadPolicyIds(allIds);
    showToast('已将全部政策监控记录标记为已读');
  };

  // CRM 管理回调
  const trackedJobIds = useMemo(() => new Set(crmItems.map((i) => i.jobId)), [crmItems]);

  const handleAddToCrm = (job: JobItem) => {
    if (trackedJobIds.has(job.id)) {
      setActiveTab('crm');
      return;
    }
    const newItem = createCrmItemFromJob(job);
    const next = [newItem, ...crmItems];
    setCrmItems(next);
    saveCrmItems(next);
    showToast(`已将「${job.employer} · ${job.category}」加入我的投递追踪表`);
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

  // 快捷复制岗位 Prompt
  const handleQuickCopyJobPrompt = async (job: JobItem) => {
    const prompt = buildJobGeminiPrompt(job, timeline, 'full_bundle');
    try {
      await navigator.clipboard.writeText(prompt);
      showToast(`已复制「${job.employer}」德语动机信+面试 Prompt，可直接粘贴至 Gemini！`);
    } catch {
      setPromptModalJob(job);
    }
  };

  const handleQuickCopyById = (jobId: string) => {
    const found = jobsData?.jobs.find((j) => j.id === jobId);
    if (found) {
      void handleQuickCopyJobPrompt(found);
    }
  };

  const switchTab = (tab: ViewTab) => {
    setActiveTab(tab);
    setMobileDrawerOpen(false);
  };

  const renderBadgeCount = (tab: ViewTab): number | null => {
    if (tab === 'jobs') return jobsData?.jobs.length ?? null;
    if (tab === 'policies') return unreadPolicyCount > 0 ? unreadPolicyCount : null;
    if (tab === 'crm') return crmItems.length > 0 ? crmItems.length : null;
    if (tab === 'portals') return resourcesData?.meta.total_resources ?? 29;
    return null;
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      {/* 移动端顶栏 */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:hidden">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => setMobileDrawerOpen(true)}
            className="rounded-lg border border-slate-200 p-1.5 text-slate-700 hover:bg-slate-100"
            aria-label="打开导航菜单"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-slate-900 text-sky-400">
              <Activity className="h-4 w-4" />
            </div>
            <div>
              <div className="text-xs font-bold tracking-tight text-slate-900">Ausbildung-BME-Hub</div>
              <div className="text-[10px] text-slate-500">留德双元制生医工个人情报中枢</div>
            </div>
          </div>
        </div>

        <button
          type="button"
          onClick={() => void fetchAllStaticIntel()}
          className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100"
          title="刷新静态情报数据"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </header>

      {/* 模块 1：顶部常驻「红线与进度驾驶舱（Dashboard Banner）」 */}
      <DashboardBanner
        policyData={policyData}
        jobsData={jobsData}
        timeline={timeline}
        unreadPolicyCount={unreadPolicyCount}
        onChangeStartDate={handleChangeStartDate}
        onNavigate={switchTab}
      />

      {/* 主体：左侧导航 + 右侧五大核心工作视图 */}
      <div className="mx-auto flex w-full max-w-7xl flex-1 gap-6 px-4 py-5 sm:px-6">
        {/* 桌面端固定侧边导航 */}
        <aside className="hidden w-60 shrink-0 lg:block">
          <div className="sticky top-5 flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-3.5 shadow-sm">
            <div>
              <div className="flex items-center justify-between border-b border-slate-100 px-2 pb-3">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-slate-900 text-sky-400">
                    <Activity className="h-4 w-4" />
                  </div>
                  <div>
                    <div className="text-xs font-bold tracking-tight text-slate-900">Ausbildung-BME-Hub</div>
                    <div className="text-[10px] text-slate-500">DIY 零中介 · 情报中枢</div>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => void fetchAllStaticIntel()}
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                  title="重新加载本地 JSON / MD 数据"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
                </button>
              </div>

              <nav className="mt-3 space-y-1" aria-label="主视图导航">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  const active = activeTab === item.id;
                  const badge = renderBadgeCount(item.id);

                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => switchTab(item.id)}
                      className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left transition ${
                        active
                          ? 'bg-slate-900 text-white shadow-sm'
                          : 'text-slate-700 hover:bg-slate-100'
                      }`}
                    >
                      <div className="flex items-center gap-2.5">
                        <Icon className={`h-4 w-4 ${active ? 'text-sky-400' : 'text-slate-400'}`} />
                        <div>
                          <div className="text-xs font-semibold">{item.label}</div>
                          <div className={`text-[10px] ${active ? 'text-slate-300' : 'text-slate-400'}`}>
                            {item.deSubLabel}
                          </div>
                        </div>
                      </div>

                      {badge !== null && (
                        <span
                          className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-bold tabular-nums ${
                            active
                              ? 'bg-white/20 text-white'
                              : item.id === 'policies' && unreadPolicyCount > 0
                                ? 'bg-rose-100 text-rose-700'
                                : 'bg-slate-100 text-slate-600'
                          }`}
                        >
                          {badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </nav>
            </div>

            {/* 侧栏底部对口德语职位词根速查卡 */}
            <div className="mt-5 rounded-xl border border-slate-200/80 bg-slate-50 p-3 text-[11px] text-slate-600">
              <div className="font-semibold text-slate-900">BME 高薪双元制核心词根</div>
              <div className="mt-1.5 space-y-1 font-mono text-[10px] text-slate-600">
                <div>• MTR / Radiologie (放射影像)</div>
                <div>• MTL / Laboranalytik (检验)</div>
                <div>• OTA / ATA (手术/麻醉技术)</div>
                <div>• Mechatroniker (医械机电)</div>
                <div>• Elektroniker EGS (医械电子)</div>
              </div>
            </div>
          </div>
        </aside>

        {/* 移动端抽屉导航 */}
        {mobileDrawerOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
            <div
              className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm"
              onClick={() => setMobileDrawerOpen(false)}
            />
            <div className="relative z-10 flex w-72 max-w-[82vw] flex-col justify-between bg-white p-4 shadow-2xl">
              <div>
                <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                  <span className="text-sm font-bold text-slate-900">情报视图导航</span>
                  <button
                    type="button"
                    onClick={() => setMobileDrawerOpen(false)}
                    className="rounded-lg p-1 text-slate-500 hover:bg-slate-100"
                  >
                    <X className="h-5 w-5" />
                  </button>
                </div>
                <nav className="mt-3 space-y-1">
                  {NAV_ITEMS.map((item) => {
                    const Icon = item.icon;
                    const active = activeTab === item.id;
                    const badge = renderBadgeCount(item.id);
                    return (
                      <button
                        key={item.id}
                        type="button"
                        onClick={() => switchTab(item.id)}
                        className={`flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left ${
                          active ? 'bg-slate-900 text-white' : 'text-slate-700 hover:bg-slate-100'
                        }`}
                      >
                        <div className="flex items-center gap-2.5">
                          <Icon className={`h-4 w-4 ${active ? 'text-sky-400' : 'text-slate-400'}`} />
                          <div>
                            <div className="text-xs font-semibold">{item.label}</div>
                            <div className={`text-[10px] ${active ? 'text-slate-300' : 'text-slate-400'}`}>
                              {item.deSubLabel}
                            </div>
                          </div>
                        </div>
                        {badge !== null && (
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 font-mono text-[10px] font-bold text-slate-700">
                            {badge}
                          </span>
                        )}
                      </button>
                    );
                  })}
                </nav>
              </div>
              <div className="border-t border-slate-100 pt-3 text-[11px] text-slate-400">
                100% 静态零成本运行于 GitHub Pages
              </div>
            </div>
          </div>
        )}

        {/* 右侧主内容区 */}
        <main className="min-w-0 flex-1 pb-12">
          {loadError && (
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
              {loadError}
            </div>
          )}

          {activeTab === 'overview' && (
            <OverviewBriefingView
              jobsData={jobsData}
              policyData={policyData}
              briefingMarkdown={briefingMarkdown}
              timeline={timeline}
              crmItems={crmItems}
              onNavigate={switchTab}
              onToast={showToast}
              onQuickCopyJobPrompt={handleQuickCopyById}
            />
          )}

          {activeTab === 'portals' && <OfficialPortalsView resourcesData={resourcesData} />}

          {activeTab === 'jobs' && (
            <JobRadarView
              jobsData={jobsData}
              trackedJobIds={trackedJobIds}
              onAddToCrm={handleAddToCrm}
              onQuickCopyPrompt={(job) => void handleQuickCopyJobPrompt(job)}
              onOpenPromptModal={(job) => setPromptModalJob(job)}
              onGoToCrm={() => switchTab('crm')}
            />
          )}

          {activeTab === 'policies' && (
            <PolicyWatcherView
              policyData={policyData}
              readPolicyIds={readPolicyIdSet}
              onMarkRead={handleMarkPolicyRead}
              onMarkAllRead={handleMarkAllPoliciesRead}
              onToast={showToast}
            />
          )}

          {activeTab === 'crm' && (
            <CrmTrackerView
              items={crmItems}
              redlineBruttoEur={policyData?.meta.redline_brutto_eur ?? 1048}
              onUpdateItem={handleUpdateCrmItem}
              onDeleteItem={handleDeleteCrmItem}
              onAddManualItem={handleAddManualCrmItem}
              onImportItems={handleImportCrmItems}
              onNavigateToJobs={() => switchTab('jobs')}
              onToast={showToast}
            />
          )}
        </main>
      </div>

      {/* Prompt 定制预览弹窗 */}
      <PromptModal
        job={promptModalJob}
        timeline={timeline}
        onClose={() => setPromptModalJob(null)}
        onCopied={showToast}
      />

      {/* 右下角全局轻提示 Toast */}
      {toastMsg && (
        <div
          role="status"
          className="fixed bottom-5 right-5 z-50 max-w-md rounded-xl border border-slate-800 bg-slate-900 px-4 py-3 text-xs font-medium text-white shadow-xl"
        >
          {toastMsg}
        </div>
      )}
    </div>
  );
};

export default App;
