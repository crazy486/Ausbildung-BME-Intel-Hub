import React, { useMemo, useState } from 'react';
import { BookOpenCheck, ExternalLink, Lightbulb, Search } from 'lucide-react';
import { ResourcesPayload } from '../types/intel';

interface OfficialPortalsViewProps {
  resourcesData: ResourcesPayload | null;
  onOpenRelatedDoc: (docId: string) => void;
}

const REDUNDANT_TAGS = new Set(['官方', '免费', '官方/权威', '免费直用']);

export const OfficialPortalsView: React.FC<OfficialPortalsViewProps> = ({
  resourcesData,
  onOpenRelatedDoc,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string>('all');

  const categories = resourcesData?.categories ?? [];

  const filteredCategories = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return categories
      .filter((cat) => selectedCategory === 'all' || cat.id === selectedCategory)
      .map((cat) => {
        const matchedItems = cat.items.filter((item) => {
          if (!q) return true;
          const haystack = `${item.zh_name} ${item.de_name} ${item.usage} ${item.bme_tip ?? ''} ${item.tags.join(' ')} ${item.url}`.toLowerCase();
          return haystack.includes(q);
        });
        return { ...cat, items: matchedItems };
      })
      .filter((cat) => cat.items.length > 0);
  }, [categories, searchQuery, selectedCategory]);

  const totalMatched = filteredCategories.reduce((sum, c) => sum + c.items.length, 0);

  return (
    <div className="space-y-6">
      {/* 顶部标题与检索框 */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-[#E4E1D8] bg-white px-6 py-5 sm:flex-row sm:items-center dark:border-slate-800 dark:bg-[#151B23]">
        <div>
          <h1 className="text-xl font-bold text-stone-900 dark:text-white">
            六大官方一手 DIY 渠道门户目录（共 {resourcesData?.meta.total_resources ?? 29} 个权威入口）
          </h1>
          <p className="mt-0.5 text-[14.5px] text-stone-600 dark:text-slate-300">
            与「官方文件库」双向联动：核心签证与薪资门户可直接点击进入站内精读元文件与红绿 Diff，无需逐站盲翻
          </p>
        </div>

        <div className="relative w-full sm:w-80 shrink-0">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-stone-400" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="搜机构或关键词：VUD / BVMed / 签证..."
            className="w-full rounded-xl border border-[#D8D4C8] bg-[#FAF9F6] py-2 pl-10 pr-3.5 text-[14.5px] text-stone-900 placeholder:text-stone-400 focus:border-brand-700 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
          />
        </div>
      </div>

      {/* 主体：左侧清爽树状目录 + 右侧宽敞双列门户卡片（绝不塞 3 列，移除重复标签噪音） */}
      <div className="grid grid-cols-1 gap-7 lg:grid-cols-12 items-start">
        <aside className="lg:col-span-3 space-y-1.5 lg:sticky lg:top-20">
          <button
            type="button"
            onClick={() => setSelectedCategory('all')}
            className={`flex w-full items-center justify-between rounded-xl px-4 py-3 text-left text-[14.5px] font-semibold transition ${
              selectedCategory === 'all'
                ? 'bg-brand-700 text-white shadow-sm dark:bg-sky-600'
                : 'bg-white text-stone-700 border border-[#E6E3DA] hover:bg-stone-50 dark:border-slate-800 dark:bg-[#151B23] dark:text-slate-300'
            }`}
          >
            <span>全部六大模块</span>
            <span className="font-mono text-[13px] tabular-nums opacity-85">{totalMatched}</span>
          </button>

          {categories.map((cat) => {
            const active = selectedCategory === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => setSelectedCategory(cat.id)}
                className={`flex w-full items-center justify-between rounded-xl px-4 py-3 text-left text-[14.5px] font-medium transition ${
                  active
                    ? 'bg-brand-700 text-white shadow-sm dark:bg-sky-600'
                    : 'bg-white text-stone-700 border border-[#E6E3DA] hover:bg-stone-50 dark:border-slate-800 dark:bg-[#151B23] dark:text-slate-300'
                }`}
              >
                <span className="truncate pr-2">{cat.zh_title}</span>
                <span className="font-mono text-[13px] tabular-nums opacity-80 shrink-0">
                  {cat.items.length}
                </span>
              </button>
            );
          })}
        </aside>

        <div className="lg:col-span-9 space-y-8">
          {filteredCategories.map((cat) => (
            <section key={cat.id} className="space-y-4">
              <div className="border-b border-[#E4E1D8] pb-3 dark:border-slate-800">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h2 className="text-lg font-bold text-stone-900 dark:text-white">{cat.zh_title}</h2>
                  <span className="font-mono text-[13.5px] text-stone-500 dark:text-slate-400">
                    {cat.de_title}
                  </span>
                </div>
                <p className="mt-1 text-[14.5px] text-stone-600 dark:text-slate-300">{cat.description}</p>
              </div>

              {/* 严格最多 2 列宽敞栅格，padding >= 24px */}
              <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
                {cat.items.map((item) => {
                  const meaningfulTags = item.tags.filter((t) => !REDUNDANT_TAGS.has(t)).slice(0, 2);
                  return (
                    <article
                      key={item.id}
                      className="flex flex-col justify-between rounded-2xl border border-[#E4E1D8] bg-white p-6 transition hover:border-stone-300 hover:shadow-sm dark:border-slate-800 dark:bg-[#151B23]"
                    >
                      <div className="space-y-3">
                        <div>
                          {meaningfulTags.length > 0 && (
                            <div className="mb-2 flex flex-wrap items-center gap-1.5">
                              {meaningfulTags.map((tag) => (
                                <span
                                  key={tag}
                                  className="rounded-md bg-stone-100 px-2.5 py-0.5 text-[12.5px] font-medium text-stone-700 whitespace-nowrap dark:bg-slate-800 dark:text-slate-300"
                                >
                                  {tag}
                                </span>
                              ))}
                            </div>
                          )}
                          <h3 className="text-[17px] font-bold leading-snug text-stone-900 dark:text-white">
                            {item.zh_name}
                          </h3>
                          <div className="mt-0.5 font-mono text-[13.5px] text-stone-500 dark:text-slate-400">
                            {item.de_name}
                          </div>
                        </div>

                        <p className="text-[15px] leading-relaxed text-stone-700 dark:text-slate-200">
                          {item.usage}
                        </p>

                        {item.bme_tip && (
                          <div className="rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] p-3.5 text-[14px] leading-relaxed text-stone-700 dark:border-slate-800 dark:bg-[#10151C] dark:text-slate-300">
                            <span className="mr-1.5 inline-flex items-center gap-1 font-semibold text-brand-800 dark:text-sky-300">
                              <Lightbulb className="h-3.5 w-3.5" />
                              BME 实操提示：
                            </span>
                            {item.bme_tip}
                          </div>
                        )}
                      </div>

                      <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-[#EFECE4] pt-4 text-[14px] dark:border-slate-800">
                        {item.related_doc_id ? (
                          <button
                            type="button"
                            onClick={() => onOpenRelatedDoc(item.related_doc_id!)}
                            className="inline-flex items-center gap-1.5 rounded-xl bg-brand-50 px-3.5 py-1.5 font-semibold text-brand-800 transition hover:bg-brand-100 whitespace-nowrap dark:bg-sky-950/60 dark:text-sky-300 dark:hover:bg-sky-900/60"
                          >
                            <BookOpenCheck className="h-4 w-4" />
                            <span>站内阅读元文件 & Diff</span>
                          </button>
                        ) : (
                          <span className="text-[13px] text-stone-400">一手权威直申门户</span>
                        )}

                        <a
                          href={item.url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 font-semibold text-brand-700 hover:underline whitespace-nowrap dark:text-sky-400"
                        >
                          <span>访问德语官网</span>
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      </div>
                    </article>
                  );
                })}
              </div>
            </section>
          ))}
        </div>
      </div>
    </div>
  );
};
