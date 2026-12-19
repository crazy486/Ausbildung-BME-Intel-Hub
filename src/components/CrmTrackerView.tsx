import React, { useEffect, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  ExternalLink,
  FileSpreadsheet,
  Plus,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import { CRM_STAGES, CrmItem, CrmStage, JobCategory } from '../types/intel';
import { exportCrmToCsv, exportCrmToJson, parseImportedCrmFile } from '../utils/storage';

interface CrmTrackerViewProps {
  open: boolean;
  items: CrmItem[];
  redlineBruttoEur: number;
  onClose: () => void;
  onUpdateItem: (id: string, patch: Partial<CrmItem>) => void;
  onDeleteItem: (id: string) => void;
  onAddManualItem: (item: CrmItem) => void;
  onImportItems: (imported: CrmItem[]) => void;
  onNavigateToJobs: () => void;
  onToast: (msg: string) => void;
}

const STAGE_BADGE_STYLE: Record<CrmStage, string> = {
  '待研究': 'bg-stone-100 text-stone-800 border-stone-300 dark:bg-slate-800 dark:text-slate-200 dark:border-slate-700',
  '准备文书': 'bg-sky-50 text-sky-900 border-sky-300 dark:bg-sky-950/60 dark:text-sky-200 dark:border-sky-800',
  '已投递': 'bg-indigo-50 text-indigo-900 border-indigo-300 dark:bg-indigo-950/60 dark:text-indigo-200 dark:border-indigo-800',
  '面试中': 'bg-amber-50 text-amber-950 border-amber-300 dark:bg-amber-950/60 dark:text-amber-200 dark:border-amber-800',
  'Offer / 拒信': 'bg-emerald-50 text-emerald-950 border-emerald-300 dark:bg-emerald-950/60 dark:text-emerald-200 dark:border-emerald-800',
};

export const CrmTrackerView: React.FC<CrmTrackerViewProps> = ({
  open,
  items,
  redlineBruttoEur,
  onClose,
  onUpdateItem,
  onDeleteItem,
  onAddManualItem,
  onImportItems,
  onNavigateToJobs,
  onToast,
}) => {
  const [stageFilter, setStageFilter] = useState<'全部' | CrmStage>('全部');
  const [showAddForm, setShowAddForm] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [newTitleDe, setNewTitleDe] = useState('');
  const [newEmployer, setNewEmployer] = useState('');
  const [newCity, setNewCity] = useState('');
  const [newCategory, setNewCategory] = useState<JobCategory>('MTR');
  const [newBrutto, setNewBrutto] = useState<string>('1368');
  const [newUrl, setNewUrl] = useState('');
  const [newLangNote, setNewLangNote] = useState('M10 考出 B1 网申 -> M14 考出 B2 换正式合同');

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const filteredItems = items.filter((i) => stageFilter === '全部' || i.stage === stageFilter);
  const stageCounts = CRM_STAGES.reduce<Record<CrmStage, number>>(
    (acc, st) => {
      acc[st] = items.filter((i) => i.stage === st).length;
      return acc;
    },
    { '待研究': 0, '准备文书': 0, '已投递': 0, '面试中': 0, 'Offer / 拒信': 0 }
  );

  const handleCreateManual = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitleDe.trim() || !newEmployer.trim()) {
      onToast('请至少填写德语岗位名称与雇主名称');
      return;
    }
    const now = new Date().toISOString();
    const parsedEur = newBrutto.trim() ? Number(newBrutto.trim()) : null;
    const manualItem: CrmItem = {
      id: `CRM-MANUAL-${Date.now()}`,
      jobId: `MANUAL-${Date.now()}`,
      title_de: newTitleDe.trim(),
      title_zh: `${newCategory}方向直投岗位`,
      employer: newEmployer.trim(),
      city: newCity.trim() || 'Deutschland',
      state: '官网直投',
      category: newCategory,
      url: newUrl.trim() || 'https://www.uniklinika.de',
      stage: '待研究',
      languageNote: newLangNote.trim(),
      confirmedBruttoEur: parsedEur !== null && !Number.isNaN(parsedEur) ? parsedEur : null,
      notes: '从 VUD 大学医院 / BVMed / SPECTARIS 官网手动录入的直投目标',
      dataOrigin: 'manual',
      addedAt: now,
      updatedAt: now,
    };
    onAddManualItem(manualItem);
    setNewTitleDe('');
    setNewEmployer('');
    setNewCity('');
    setNewUrl('');
    setShowAddForm(false);
    onToast(`已手动新增「${manualItem.employer}」至投递追踪表`);
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      const imported = parseImportedCrmFile(text, file.name);
      if (imported.length === 0) {
        onToast('未在文件中解析到有效记录，请检查 JSON/CSV 格式');
      } else {
        onImportItems(imported);
        onToast(`成功导入并合并 ${imported.length} 条投递追踪记录`);
      }
    } catch {
      onToast('文件解析失败，请上传本平台导出的 JSON 或 CSV 备份文件');
    } finally {
      e.target.value = '';
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-label="个人投递追踪工作区">
      <div className="fixed inset-0 bg-stone-950/45 backdrop-blur-[2px]" onClick={onClose} />

      <div className="relative z-10 flex h-full w-full max-w-4xl flex-col bg-[#F7F6F2] shadow-2xl dark:bg-[#0D1117]">
        {/* 顶栏 */}
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[#E4E1D8] bg-white px-6 py-5 sm:px-8 dark:border-slate-800 dark:bg-[#151B23]">
          <div>
            <h2 className="text-xl font-bold text-stone-900 dark:text-white">
              我的双元制 DIY 投递追踪（本地 CRM · 共 {items.length} 个席位）
            </h2>
            <p className="mt-0.5 text-[14px] text-stone-500 dark:text-slate-400">
              数据持久化于本地浏览器，实时核验首年税前是否达标 ≥ {redlineBruttoEur.toLocaleString()} € 免自保金红线
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-stone-200 p-2 text-stone-500 hover:bg-stone-100 hover:text-stone-900 dark:border-slate-700 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white"
            aria-label="关闭投递追踪"
          >
            <X className="h-5 w-5" />
          </button>
        </header>

        {/* 主体 */}
        <div className="flex-1 overflow-y-auto p-6 sm:p-8 space-y-6">
          {/* 操作栏 + 漏斗筛选 */}
          <div className="rounded-2xl border border-[#E4E1D8] bg-white p-5 space-y-4 dark:border-slate-800 dark:bg-[#151B23]">
            <div className="flex flex-wrap items-center justify-between gap-2.5">
              <button
                type="button"
                onClick={() => setShowAddForm((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-brand-700 px-4 py-2 text-[14px] font-semibold text-white hover:bg-brand-800 whitespace-nowrap dark:bg-sky-600 dark:hover:bg-sky-500"
              >
                <Plus className="h-4 w-4" />
                <span>手动新增官网直投岗</span>
              </button>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    exportCrmToJson(items);
                    onToast('已导出 CRM JSON 备份文件');
                  }}
                  disabled={items.length === 0}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[13.5px] font-medium text-stone-700 hover:bg-stone-50 disabled:opacity-40 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  <Download className="h-4 w-4" />
                  <span>导出 JSON</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    exportCrmToCsv(items);
                    onToast('已导出 UTF-8 BOM CSV（Excel 打开无乱码）');
                  }}
                  disabled={items.length === 0}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[13.5px] font-medium text-stone-700 hover:bg-stone-50 disabled:opacity-40 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  <FileSpreadsheet className="h-4 w-4" />
                  <span>导出 CSV</span>
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".json,.csv,application/json,text/csv"
                  onChange={handleFileChange}
                  className="hidden"
                />
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#D8D4C8] bg-[#FAF9F6] px-3.5 py-2 text-[13.5px] font-medium text-stone-700 hover:bg-stone-100 whitespace-nowrap dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                >
                  <Upload className="h-4 w-4" />
                  <span>导入备份</span>
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-6">
              <button
                type="button"
                onClick={() => setStageFilter('全部')}
                className={`rounded-xl border p-3 text-left transition ${
                  stageFilter === '全部'
                    ? 'border-brand-700 bg-brand-700 text-white dark:border-sky-600 dark:bg-sky-600'
                    : 'border-[#E6E3DA] bg-[#FAF9F6] text-stone-700 dark:border-slate-800 dark:bg-[#10151C] dark:text-slate-300'
                }`}
              >
                <div className="text-[13px] opacity-85 whitespace-nowrap">全部追踪</div>
                <div className="mt-0.5 font-mono text-lg font-bold tabular-nums">{items.length}</div>
              </button>
              {CRM_STAGES.map((stage) => {
                const active = stageFilter === stage;
                return (
                  <button
                    key={stage}
                    type="button"
                    onClick={() => setStageFilter(active ? '全部' : stage)}
                    className={`rounded-xl border p-3 text-left transition ${
                      active
                        ? 'border-brand-700 bg-brand-700 text-white dark:border-sky-600 dark:bg-sky-600'
                        : 'border-[#E6E3DA] bg-[#FAF9F6] text-stone-700 dark:border-slate-800 dark:bg-[#10151C] dark:text-slate-300'
                    }`}
                  >
                    <div className="text-[13px] opacity-85 whitespace-nowrap">{stage}</div>
                    <div className="mt-0.5 font-mono text-lg font-bold tabular-nums">{stageCounts[stage]}</div>
                  </button>
                );
              })}
            </div>

            {showAddForm && (
              <form
                onSubmit={handleCreateManual}
                className="rounded-xl border border-[#E6E3DA] bg-[#FAF9F6] p-5 space-y-3.5 dark:border-slate-800 dark:bg-[#10151C]"
              >
                <div className="text-[14.5px] font-bold text-stone-900 dark:text-white">
                  手动录入直投目标（如 VUD 大学医院官网或医械名企 Karriere 通道发现的席位）
                </div>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <input
                    type="text"
                    required
                    placeholder="德语岗位名 *（如 Ausbildung MTR (m/w/d)）"
                    value={newTitleDe}
                    onChange={(e) => setNewTitleDe(e.target.value)}
                    className="rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[14px] dark:border-slate-700 dark:bg-slate-900"
                  />
                  <input
                    type="text"
                    required
                    placeholder="德国雇主名 *（如 Uniklinik Köln）"
                    value={newEmployer}
                    onChange={(e) => setNewEmployer(e.target.value)}
                    className="rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[14px] dark:border-slate-700 dark:bg-slate-900"
                  />
                  <input
                    type="text"
                    placeholder="所在城市（如 Köln）"
                    value={newCity}
                    onChange={(e) => setNewCity(e.target.value)}
                    className="rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[14px] dark:border-slate-700 dark:bg-slate-900"
                  />
                  <select
                    value={newCategory}
                    onChange={(e) => setNewCategory(e.target.value as JobCategory)}
                    className="rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[14px] dark:border-slate-700 dark:bg-slate-900"
                  >
                    <option value="MTR">MTR (放射医学技术)</option>
                    <option value="MTL">MTL (医学检验分析)</option>
                    <option value="OTA-ATA">OTA-ATA (手术/麻醉助理)</option>
                    <option value="医械工业">医械工业 (机电/电子)</option>
                    <option value="护理">护理 (临床高薪保底)</option>
                  </select>
                  <input
                    type="number"
                    placeholder="首年税前月薪 € (如 1368)"
                    value={newBrutto}
                    onChange={(e) => setNewBrutto(e.target.value)}
                    className="rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 font-mono text-[14px] dark:border-slate-700 dark:bg-slate-900"
                  />
                  <input
                    type="url"
                    placeholder="网申链接 https://..."
                    value={newUrl}
                    onChange={(e) => setNewUrl(e.target.value)}
                    className="rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[14px] dark:border-slate-700 dark:bg-slate-900"
                  />
                </div>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <input
                    type="text"
                    placeholder="语言与认证备注"
                    value={newLangNote}
                    onChange={(e) => setNewLangNote(e.target.value)}
                    className="w-full sm:w-96 rounded-xl border border-[#D8D4C8] bg-white px-3.5 py-2 text-[14px] dark:border-slate-700 dark:bg-slate-900"
                  />
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setShowAddForm(false)}
                      className="rounded-xl border border-stone-300 bg-white px-4 py-2 text-[14px] text-stone-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                    >
                      取消
                    </button>
                    <button
                      type="submit"
                      className="rounded-xl bg-brand-700 px-5 py-2 text-[14px] font-semibold text-white hover:bg-brand-800 dark:bg-sky-600"
                    >
                      保存至追踪表
                    </button>
                  </div>
                </div>
              </form>
            )}
          </div>

          {/* 列表内容 */}
          {filteredItems.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#D8D4C8] bg-white p-12 text-center space-y-4 dark:border-slate-700 dark:bg-[#151B23]">
              <p className="text-[15.5px] text-stone-600 dark:text-slate-300">
                {items.length === 0
                  ? '投递追踪表目前为空。可在「BME 岗位雷达」挑选高梯度医院或医械企业一键加入。'
                  : `「${stageFilter}」阶段下暂无岗位记录。`}
              </p>
              {items.length === 0 && (
                <button
                  type="button"
                  onClick={() => {
                    onClose();
                    onNavigateToJobs();
                  }}
                  className="inline-flex items-center gap-2 rounded-xl bg-brand-700 px-5 py-2.5 text-[14.5px] font-semibold text-white hover:bg-brand-800 dark:bg-sky-600"
                >
                  前往 BME 岗位雷达挑选岗位
                </button>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              {filteredItems.map((item) => {
                const eur = item.confirmedBruttoEur;
                const belowRedline = eur !== null && eur < redlineBruttoEur;
                const passRedline = eur !== null && eur >= redlineBruttoEur;

                return (
                  <div
                    key={item.id}
                    className={`rounded-2xl border bg-white p-5 dark:bg-[#151B23] ${
                      belowRedline
                        ? 'border-rose-300 dark:border-rose-800'
                        : 'border-[#E4E1D8] dark:border-slate-800'
                    }`}
                  >
                    <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                      <div>
                        <div className="flex flex-wrap items-center gap-2 text-[13.5px]">
                          <span className="rounded-md bg-brand-50 px-2.5 py-0.5 font-semibold text-brand-800 dark:bg-sky-950/60 dark:text-sky-300">
                            {item.category}
                          </span>
                          <span className="font-bold text-stone-900 dark:text-white">{item.employer}</span>
                          <span className="text-stone-500 dark:text-slate-400">· {item.city}</span>
                          <a
                            href={item.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline dark:text-sky-400"
                          >
                            <span>直投源</span>
                            <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                        </div>
                        <h3 className="mt-1.5 text-[16px] font-bold text-stone-900 dark:text-slate-100">
                          {item.title_zh || item.title_de}
                        </h3>
                      </div>

                      <div className="flex shrink-0 items-center gap-2">
                        <select
                          aria-label={`修改 ${item.employer} 投递阶段`}
                          value={item.stage}
                          onChange={(e) =>
                            onUpdateItem(item.id, {
                              stage: e.target.value as CrmStage,
                              updatedAt: new Date().toISOString(),
                            })
                          }
                          className={`rounded-xl border px-3 py-1.5 text-[13.5px] font-semibold focus:outline-none ${STAGE_BADGE_STYLE[item.stage]}`}
                        >
                          {CRM_STAGES.map((st) => (
                            <option key={st} value={st}>
                              {st}
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          onClick={() => onDeleteItem(item.id)}
                          className="rounded-xl p-2 text-stone-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/50"
                          title="从追踪表移除"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>

                    <div className="mt-4 grid grid-cols-1 gap-4 border-t border-[#EFECE4] pt-4 md:grid-cols-12 text-[13.5px] dark:border-slate-800">
                      <div className="md:col-span-4">
                        <label className="block font-medium text-stone-500 dark:text-slate-400">
                          首年税前月薪 (€/月 · 红线 ≥{redlineBruttoEur}€)
                        </label>
                        <div className="mt-1 flex items-center gap-2">
                          <input
                            type="number"
                            value={eur ?? ''}
                            placeholder="待核实"
                            onChange={(e) => {
                              const raw = e.target.value.trim();
                              onUpdateItem(item.id, {
                                confirmedBruttoEur: raw === '' ? null : Number(raw),
                                updatedAt: new Date().toISOString(),
                              });
                            }}
                            className="w-28 rounded-lg border border-[#D8D4C8] bg-[#FAF9F6] px-3 py-1.5 font-mono text-[14px] text-stone-900 tabular-nums dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                          />
                          {passRedline && (
                            <span className="inline-flex items-center gap-1 font-semibold text-emerald-700 whitespace-nowrap dark:text-emerald-400">
                              <CheckCircle2 className="h-4 w-4" />
                              免自保金
                            </span>
                          )}
                          {belowRedline && (
                            <span className="inline-flex items-center gap-1 font-semibold text-rose-700 whitespace-nowrap dark:text-rose-400">
                              <AlertTriangle className="h-4 w-4" />
                              差 {redlineBruttoEur - (eur ?? 0)}€
                            </span>
                          )}
                        </div>
                      </div>

                      <div className="md:col-span-4">
                        <label className="block font-medium text-stone-500 dark:text-slate-400">
                          语言与州级学历认证备注
                        </label>
                        <input
                          type="text"
                          value={item.languageNote}
                          onChange={(e) =>
                            onUpdateItem(item.id, {
                              languageNote: e.target.value,
                              updatedAt: new Date().toISOString(),
                            })
                          }
                          className="mt-1 w-full rounded-lg border border-[#D8D4C8] bg-[#FAF9F6] px-3 py-1.5 text-[14px] text-stone-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                        />
                      </div>

                      <div className="md:col-span-4">
                        <label className="block font-medium text-stone-500 dark:text-slate-400">
                          面试与跟进备忘录
                        </label>
                        <input
                          type="text"
                          value={item.notes}
                          onChange={(e) =>
                            onUpdateItem(item.id, {
                              notes: e.target.value,
                              updatedAt: new Date().toISOString(),
                            })
                          }
                          className="mt-1 w-full rounded-lg border border-[#D8D4C8] bg-[#FAF9F6] px-3 py-1.5 text-[14px] text-stone-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                        />
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
