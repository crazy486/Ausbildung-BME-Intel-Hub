import React, { useMemo, useState } from 'react';
import { CheckCircle2, ExternalLink, Lightbulb, Search, Tag } from 'lucide-react';
import { ResourcesPayload } from '../types/intel';

interface OfficialPortalsViewProps {
  resourcesData: ResourcesPayload | null;
}

export const OfficialPortalsView: React.FC<OfficialPortalsViewProps> = ({ resourcesData }) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [selectedTag, setSelectedTag] = useState<string>('all');

  const categories = resourcesData?.categories ?? [];

  const allTags = useMemo(() => {
    const tagSet = new Set<string>();
    categories.forEach((cat) => {
      cat.items.forEach((item) => {
        item.tags.forEach((t) => tagSet.add(t));
      });
    });
    return Array.from(tagSet);
  }, [categories]);

  const filteredCategories = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return categories
      .filter((cat) => selectedCategory === 'all' || cat.id === selectedCategory)
      .map((cat) => {
        const matchedItems = cat.items.filter((item) => {
          const tagOk = selectedTag === 'all' || item.tags.includes(selectedTag);
          if (!tagOk) return false;
          if (!q) return true;
          const haystack = `${item.zh_name} ${item.de_name} ${item.usage} ${item.bme_tip ?? ''} ${item.tags.join(' ')} ${item.url}`.toLowerCase();
          return haystack.includes(q);
        });
        return { ...cat, items: matchedItems };
      })
      .filter((cat) => cat.items.length > 0);
  }, [categories, searchQuery, selectedCategory, selectedTag]);

  const totalMatchedCount = filteredCategories.reduce((sum, c) => sum + c.items.length, 0);

  return (
    <div className="space-y-5">
      {/* 顶部检索与分类筛选栏 */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex flex-col justify-between gap-3 md:flex-row md:items-center">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              六大官方一手 DIY 渠道分类门户（共 {resourcesData?.meta.total_resources ?? 29} 个权威直达入口）
            </h2>
            <p className="text-xs text-slate-500">
              保留原始德语机构名与中文实操指南，绕开一切付费信息差，当前匹配 {totalMatchedCount} 个入口
            </p>
          </div>

          <div className="relative w-full md:w-80">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="搜中/德关键词：TVAöD / VUD / B2 / 签证..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 placeholder:text-slate-400 focus:border-slate-900 focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        {/* 6 大分类切换 Pills */}
        <div className="mt-3.5 flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedCategory('all')}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              selectedCategory === 'all'
                ? 'bg-slate-900 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            全部六大类 ({resourcesData?.meta.total_resources ?? 29})
          </button>
          {categories.map((cat) => (
            <button
              key={cat.id}
              type="button"
              onClick={() => setSelectedCategory(cat.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                selectedCategory === cat.id
                  ? 'bg-slate-900 text-white'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              {cat.zh_title} ({cat.items.length})
            </button>
          ))}
        </div>

        {/* 标签快捷过滤 */}
        <div className="mt-3 flex items-center gap-1.5 overflow-x-auto border-t border-slate-100 pt-2.5 pb-0.5">
          <Tag className="h-3.5 w-3.5 shrink-0 text-slate-400" />
          <button
            type="button"
            onClick={() => setSelectedTag('all')}
            className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
              selectedTag === 'all'
                ? 'bg-sky-100 text-sky-800'
                : 'bg-slate-50 text-slate-600 hover:bg-slate-100'
            }`}
          >
            全部标签
          </button>
          {allTags.map((tag) => (
            <button
              key={tag}
              type="button"
              onClick={() => setSelectedTag(selectedTag === tag ? 'all' : tag)}
              className={`shrink-0 rounded-full px-2.5 py-0.5 text-[11px] font-medium transition ${
                selectedTag === tag
                  ? 'bg-sky-700 text-white'
                  : 'bg-slate-50 text-slate-600 hover:bg-slate-100'
              }`}
            >
              {tag}
            </button>
          ))}
        </div>
      </div>

      {/* 分类门户列表 */}
      {filteredCategories.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
          未找到匹配的官方入口，请尝试清空搜索词或切换分类标签。
        </div>
      ) : (
        filteredCategories.map((cat) => (
          <section key={cat.id} className="space-y-3">
            <div className="flex flex-col justify-between gap-1 px-1 sm:flex-row sm:items-baseline">
              <div>
                <h3 className="text-sm font-bold text-slate-900">{cat.zh_title}</h3>
                <p className="font-mono text-[11px] text-slate-500">{cat.de_title}</p>
              </div>
              <p className="text-xs text-slate-500">{cat.description}</p>
            </div>

            <div className="grid grid-cols-1 gap-3.5 md:grid-cols-2 xl:grid-cols-3">
              {cat.items.map((item) => (
                <article
                  key={item.id}
                  className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-4 transition hover:border-slate-300 hover:shadow-sm"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1">
                        {item.is_official && (
                          <span className="inline-flex items-center gap-0.5 rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                            <CheckCircle2 className="h-2.5 w-2.5 text-sky-400" />
                            官方/权威
                          </span>
                        )}
                        {item.is_free && (
                          <span className="rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-700">
                            免费直用
                          </span>
                        )}
                        {item.tags
                          .filter((t) => t !== '官方' && t !== '免费' && t !== '完全免费')
                          .slice(0, 2)
                          .map((t) => (
                            <span
                              key={t}
                              className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600"
                            >
                              {t}
                            </span>
                          ))}
                      </div>
                    </div>

                    <h4 className="mt-2.5 text-sm font-bold text-slate-900">{item.zh_name}</h4>
                    <div className="mt-0.5 text-[11px] font-medium text-slate-500">{item.de_name}</div>

                    <p className="mt-2.5 text-xs leading-relaxed text-slate-700">{item.usage}</p>

                    {item.bme_tip && (
                      <div className="mt-2.5 rounded-xl border border-sky-100 bg-sky-50/60 p-2.5 text-[11px] leading-relaxed text-sky-950">
                        <span className="inline-flex items-center gap-1 font-semibold text-sky-800">
                          <Lightbulb className="h-3 w-3" />
                          BME 实战锦囊：
                        </span>
                        <span>{item.bme_tip}</span>
                      </div>
                    )}
                  </div>

                  <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
                    <span className="max-w-[180px] truncate font-mono text-[10px] text-slate-400" title={item.url}>
                      {item.url.replace(/^https?:\/\//, '')}
                    </span>
                    <div className="flex items-center gap-1.5">
                      {item.secondary_url && (
                        <a
                          href={item.secondary_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
                        >
                          <span>主站</span>
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-slate-800"
                      >
                        <span>一键直达</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          </section>
        ))
      )}
    </div>
  );
};
