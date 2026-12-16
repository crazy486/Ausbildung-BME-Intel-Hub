import React, { useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  ExternalLink,
  FileSpreadsheet,
  Plus,
  Trash2,
  Upload,
} from 'lucide-react';
import { CRM_STAGES, CrmItem, CrmStage, JobCategory } from '../types/intel';
import { exportCrmToCsv, exportCrmToJson, parseImportedCrmFile } from '../utils/storage';

interface CrmTrackerViewProps {
  items: CrmItem[];
  redlineBruttoEur: number;
  onUpdateItem: (id: string, patch: Partial<CrmItem>) => void;
  onDeleteItem: (id: string) => void;
  onAddManualItem: (item: CrmItem) => void;
  onImportItems: (imported: CrmItem[]) => void;
  onNavigateToJobs: () => void;
  onToast: (msg: string) => void;
}

const STAGE_BADGE_STYLE: Record<CrmStage, string> = {
  '待研究': 'bg-slate-100 text-slate-800 border-slate-300',
  '准备文书': 'bg-sky-50 text-sky-800 border-sky-300',
  '已投递': 'bg-indigo-50 text-indigo-800 border-indigo-300',
  '面试中': 'bg-amber-50 text-amber-900 border-amber-300',
  'Offer / 拒信': 'bg-emerald-50 text-emerald-900 border-emerald-300',
};

export const CrmTrackerView: React.FC<CrmTrackerViewProps> = ({
  items,
  redlineBruttoEur,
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

  // 手动新增直投岗位表单状态
  const [newTitleDe, setNewTitleDe] = useState('');
  const [newEmployer, setNewEmployer] = useState('');
  const [newCity, setNewCity] = useState('');
  const [newCategory, setNewCategory] = useState<JobCategory>('MTR');
  const [newBrutto, setNewBrutto] = useState<string>('1215');
  const [newUrl, setNewUrl] = useState('');
  const [newLangNote, setNewLangNote] = useState('目标 B2（网申 B1 + 在读证明）');

  const filteredItems = items.filter((i) => stageFilter === '全部' || i.stage === stageFilter);

  const stageCounts = CRM_STAGES.reduce<Record<CrmStage, number>>(
    (acc, st) => {
      acc[st] = items.filter((i) => i.stage === st).length;
      return acc;
    },
    {
      '待研究': 0,
      '准备文书': 0,
      '已投递': 0,
      '面试中': 0,
      'Offer / 拒信': 0,
    }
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
      state: '自建直投',
      category: newCategory,
      url: newUrl.trim() || 'https://www.uniklinika.de',
      stage: '待研究',
      languageNote: newLangNote.trim(),
      confirmedBruttoEur: parsedEur !== null && !Number.isNaN(parsedEur) ? parsedEur : null,
      notes: '从 VUD 大学医院 / BVMed / SPECTARIS 名录手动录入的官网直投目标',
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
        onToast('未在文件中解析到有效的投递记录，请检查 JSON/CSV 格式');
      } else {
        onImportItems(imported);
        onToast(`成功导入并合并 ${imported.length} 条投递追踪记录！`);
      }
    } catch {
      onToast('文件解析失败，请确认上传的是本平台导出的 JSON 或 CSV 备份文件');
    } finally {
      e.target.value = '';
    }
  };

  return (
    <div className="space-y-5">
      {/* 顶部漏斗概览 + 导入导出备份工具栏 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col justify-between gap-3 lg:flex-row lg:items-center">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              我的双元制 DIY 投递追踪（本地 CRM · 共 {items.length} 个席位）
            </h2>
            <p className="text-xs text-slate-500">
              数据安全存储在当前浏览器 <code>localStorage</code>，自动校验合同薪资是否达标 §16a 免自保金线（≥{' '}
              {redlineBruttoEur.toLocaleString()} € 税前），请定期导出 JSON/CSV 备份。
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowAddForm((v) => !v)}
              className="inline-flex items-center gap-1 rounded-xl bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>手动录入官网直投岗</span>
            </button>

            <button
              type="button"
              onClick={() => {
                exportCrmToJson(items);
                onToast('已导出 CRM JSON 完整备份文件');
              }}
              disabled={items.length === 0}
              className="inline-flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5" />
              <span>导出 JSON</span>
            </button>

            <button
              type="button"
              onClick={() => {
                exportCrmToCsv(items);
                onToast('已导出 UTF-8 BOM CSV 表格（Excel 打开中德文无乱码）');
              }}
              disabled={items.length === 0}
              className="inline-flex items-center gap-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              <FileSpreadsheet className="h-3.5 w-3.5" />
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
              className="inline-flex items-center gap-1 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <Upload className="h-3.5 w-3.5" />
              <span>导入 JSON/CSV</span>
            </button>
          </div>
        </div>

        {/* 5 阶段状态漏斗卡片 */}
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-6">
          <button
            type="button"
            onClick={() => setStageFilter('全部')}
            className={`rounded-xl border p-2.5 text-left transition ${
              stageFilter === '全部'
                ? 'border-slate-900 bg-slate-900 text-white'
                : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-300'
            }`}
          >
            <div className="text-[11px] opacity-80">全部追踪</div>
            <div className="mt-0.5 font-mono text-lg font-bold tabular-nums">{items.length}</div>
          </button>

          {CRM_STAGES.map((stage) => {
            const active = stageFilter === stage;
            return (
              <button
                key={stage}
                type="button"
                onClick={() => setStageFilter(active ? '全部' : stage)}
                className={`rounded-xl border p-2.5 text-left transition ${
                  active
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-300'
                }`}
              >
                <div className="text-[11px] opacity-80">{stage}</div>
                <div className="mt-0.5 font-mono text-lg font-bold tabular-nums">{stageCounts[stage]}</div>
              </button>
            );
          })}
        </div>

        {/* 手动录入直投岗位折叠表单 */}
        {showAddForm && (
          <form
            onSubmit={handleCreateManual}
            className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3"
          >
            <div className="text-xs font-bold text-slate-900">
              手动添加直投岗位（适用于从 VUD 37 家大学医院官网或 BVMed/SPECTARIS 企业官网发现的席位）
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <input
                type="text"
                required
                placeholder="德语岗位名 *（如 Ausbildung MTR (m/w/d)）"
                value={newTitleDe}
                onChange={(e) => setNewTitleDe(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
              />
              <input
                type="text"
                required
                placeholder="德国雇主名 *（如 Uniklinik Köln）"
                value={newEmployer}
                onChange={(e) => setNewEmployer(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
              />
              <input
                type="text"
                placeholder="所在城市（如 Köln）"
                value={newCity}
                onChange={(e) => setNewCity(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
              />
              <select
                value={newCategory}
                onChange={(e) => setNewCategory(e.target.value as JobCategory)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
              >
                <option value="MTR">MTR (放射医学技术)</option>
                <option value="MTL">MTL (医学检验分析)</option>
                <option value="OTA-ATA">OTA-ATA (手术/麻醉助理)</option>
                <option value="医械工业">医械工业 (机电/电子/精密机械)</option>
                <option value="护理">护理 (临床高薪保底)</option>
                <option value="其他">其他</option>
              </select>
              <input
                type="number"
                placeholder="首年税前月薪 € (如 1215)"
                value={newBrutto}
                onChange={(e) => setNewBrutto(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 font-mono text-xs focus:border-slate-900 focus:outline-none"
              />
              <input
                type="url"
                placeholder="网申链接 https://..."
                value={newUrl}
                onChange={(e) => setNewUrl(e.target.value)}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
              />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <input
                type="text"
                placeholder="语言门槛备注（如 B2 Goethe / telc）"
                value={newLangNote}
                onChange={(e) => setNewLangNote(e.target.value)}
                className="w-full sm:w-80 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs focus:border-slate-900 focus:outline-none"
              />
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddForm(false)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-700"
                >
                  取消
                </button>
                <button
                  type="submit"
                  className="rounded-lg bg-slate-900 px-4 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
                >
                  保存至追踪表
                </button>
              </div>
            </div>
          </form>
        )}
      </div>

      {/* 追踪条目列表 */}
      {filteredItems.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center space-y-3">
          <p className="text-xs text-slate-500">
            {items.length === 0
              ? '你的本地投递追踪表还是空的。去「BME 岗位雷达」一键挑选高匹配大学医院/医械大厂加入吧！'
              : `当前「${stageFilter}」阶段下暂无岗位记录。`}
          </p>
          {items.length === 0 && (
            <button
              type="button"
              onClick={onNavigateToJobs}
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              <span>前往 BME 岗位雷达挑岗位</span>
            </button>
          )}
        </div>
      ) : (
        <div className="space-y-3">
          {filteredItems.map((item) => {
            const eur = item.confirmedBruttoEur;
            const belowRedline = eur !== null && eur < redlineBruttoEur;
            const passRedline = eur !== null && eur >= redlineBruttoEur;

            return (
              <div
                key={item.id}
                className={`rounded-2xl border bg-white p-4 transition ${
                  belowRedline ? 'border-rose-300 bg-rose-50/20' : 'border-slate-200'
                }`}
              >
                <div className="flex flex-col justify-between gap-3 lg:flex-row lg:items-start">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded bg-sky-50 px-2 py-0.5 text-[11px] font-semibold text-sky-800">
                        {item.category}
                      </span>
                      <span className="text-xs font-bold text-slate-900">{item.employer}</span>
                      <span className="text-xs text-slate-500">· {item.city}</span>
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-0.5 text-xs font-medium text-sky-700 hover:underline"
                      >
                        <span>岗位链接</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>
                    <h3 className="mt-1 text-sm font-bold text-slate-900">{item.title_de}</h3>
                  </div>

                  {/* 状态流转下拉框 + 删除 */}
                  <div className="flex shrink-0 items-center gap-2">
                    <label className="text-[11px] text-slate-500">当前状态:</label>
                    <select
                      aria-label={`修改 ${item.employer} 投递阶段`}
                      value={item.stage}
                      onChange={(e) =>
                        onUpdateItem(item.id, {
                          stage: e.target.value as CrmStage,
                          updatedAt: new Date().toISOString(),
                        })
                      }
                      className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold focus:outline-none ${
                        STAGE_BADGE_STYLE[item.stage]
                      }`}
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
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      title="从追踪表移除"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* 可编辑字段网格：首年税前月薪（实时 §16a 校验） + 语言要求 + 备注 */}
                <div className="mt-3 grid grid-cols-1 gap-3 border-t border-slate-100 pt-3 md:grid-cols-12">
                  <div className="md:col-span-3">
                    <label className="block text-[11px] font-medium text-slate-500">
                      首年税前月薪 (€/月 · 校验 ≥{redlineBruttoEur}€)
                    </label>
                    <div className="mt-1 flex items-center gap-1.5">
                      <input
                        type="number"
                        value={eur ?? ''}
                        placeholder="待确认"
                        onChange={(e) => {
                          const raw = e.target.value.trim();
                          onUpdateItem(item.id, {
                            confirmedBruttoEur: raw === '' ? null : Number(raw),
                            updatedAt: new Date().toISOString(),
                          });
                        }}
                        className="w-28 rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1 font-mono text-xs text-slate-900 focus:border-slate-900 focus:bg-white focus:outline-none tabular-nums"
                      />
                      {passRedline && (
                        <span className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-emerald-700">
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          免自保金
                        </span>
                      )}
                      {belowRedline && (
                        <span className="inline-flex items-center gap-0.5 text-[11px] font-semibold text-rose-700">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          差 {redlineBruttoEur - (eur ?? 0)}€/月
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="md:col-span-4">
                    <label className="block text-[11px] font-medium text-slate-500">语言证书与学历认证要求备注</label>
                    <input
                      type="text"
                      value={item.languageNote}
                      placeholder="例如：B2 telc + 巴伐利亚州高中学历认证"
                      onChange={(e) =>
                        onUpdateItem(item.id, {
                          languageNote: e.target.value,
                          updatedAt: new Date().toISOString(),
                        })
                      }
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1 text-xs text-slate-900 focus:border-slate-900 focus:bg-white focus:outline-none"
                    />
                  </div>

                  <div className="md:col-span-5">
                    <label className="block text-[11px] font-medium text-slate-500">面试 / 文书跟进备忘录</label>
                    <input
                      type="text"
                      value={item.notes}
                      placeholder="记录网申截止日、联系人邮箱或面试复盘..."
                      onChange={(e) =>
                        onUpdateItem(item.id, {
                          notes: e.target.value,
                          updatedAt: new Date().toISOString(),
                        })
                      }
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1 text-xs text-slate-900 focus:border-slate-900 focus:bg-white focus:outline-none"
                    />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
