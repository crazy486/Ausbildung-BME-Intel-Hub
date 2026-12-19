import React, { useEffect, useState } from 'react';
import { Check, Copy, ExternalLink, Sparkles, X } from 'lucide-react';
import { JobDetailRecord, JobItem } from '../types/intel';
import { PrepTimelineMetrics } from '../utils/timeline';
import { buildJobGeminiPrompt, JobPromptMode } from '../utils/prompts';

interface PromptModalProps {
  job: JobItem | null;
  detail?: JobDetailRecord | null;
  timeline: PrepTimelineMetrics;
  onClose: () => void;
  onCopied: (msg: string) => void;
}

const MODE_OPTIONS: { id: JobPromptMode; label: string; desc: string }[] = [
  { id: 'full_bundle', label: '动机信 + 5问面试包', desc: '一次性生成德语 Anschreiben 与核心面试攻防模板' },
  { id: 'anschreiben', label: '专攻德语 Anschreiben', desc: 'DIN 5008 一页纸动机信，深度化解本科高学历顾虑' },
  { id: 'interview', label: '模拟德国 HR 面试', desc: '6 道高频追问 + B2 口语高分回答 + 反问雇主清单' },
  { id: 'hr_inquiry', label: '投递前德语问询邮件', desc: '礼貌确认国际直申、B1/B2 递交节点及首年 ≥1,048€ 津贴' },
];

export const PromptModal: React.FC<PromptModalProps> = ({
  job,
  detail,
  timeline,
  onClose,
  onCopied,
}) => {
  const [mode, setMode] = useState<JobPromptMode>('full_bundle');
  const [text, setText] = useState('');
  const [copiedLocal, setCopiedLocal] = useState(false);

  useEffect(() => {
    if (job) {
      setText(buildJobGeminiPrompt(job, timeline, mode, detail));
      setCopiedLocal(false);
    }
  }, [job, detail, timeline, mode]);

  if (!job) return null;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedLocal(true);
      onCopied(`已复制「${job.employer_zh}」定制 Prompt，可直接粘贴至 Gemini 网页版`);
      setTimeout(() => setCopiedLocal(false), 2000);
    } catch {
      onCopied('浏览器剪贴板受限，请手动全选文本框复制');
    }
  };

  return (
    <div
      className="fixed inset-0 z-[60] flex items-center justify-center bg-stone-950/55 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="prompt-modal-title"
    >
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-[#E4E1D8] bg-white shadow-2xl dark:border-slate-800 dark:bg-[#151B23]">
        <div className="flex items-start justify-between gap-4 border-b border-[#ECE9E0] px-6 py-5 dark:border-slate-800">
          <div>
            <div className="flex items-center gap-2 text-[13.5px] font-semibold text-brand-700 dark:text-sky-400">
              <Sparkles className="h-4 w-4" />
              <span>Gemini 订阅协作提示词生成器（已嵌入真实招工原文）</span>
            </div>
            <h3 id="prompt-modal-title" className="mt-1 text-lg font-bold text-stone-900 dark:text-white">
              {job.title_zh}
            </h3>
            <p className="text-[14px] text-stone-500 dark:text-slate-400">
              {job.employer_zh} ({job.employer}) · {job.location_zh}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-stone-400 hover:bg-stone-100 hover:text-stone-800 dark:hover:bg-slate-800 dark:hover:text-white"
            aria-label="关闭弹窗"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="border-b border-[#ECE9E0] bg-[#FAF9F6] px-6 py-3.5 dark:border-slate-800 dark:bg-[#10151C]">
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            {MODE_OPTIONS.map((opt) => {
              const active = mode === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setMode(opt.id)}
                  className={`rounded-xl border px-3 py-2.5 text-left transition ${
                    active
                      ? 'border-brand-700 bg-brand-700 text-white shadow-sm dark:border-sky-600 dark:bg-sky-600'
                      : 'border-[#E4E1D8] bg-white text-stone-800 hover:border-stone-300 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200'
                  }`}
                >
                  <div className="text-[13.5px] font-bold">{opt.label}</div>
                  <div className={`mt-0.5 line-clamp-1 text-[12.5px] ${active ? 'text-white/85' : 'text-stone-500 dark:text-slate-400'}`}>
                    {opt.desc}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          <label className="mb-2 block text-[14px] font-medium text-stone-600 dark:text-slate-300">
            可在此直接微调你的本科课程或实验项目细节，随后一键复制：
          </label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={14}
            className="w-full rounded-xl border border-[#D8D4C8] bg-[#FCFBF9] p-4 font-mono text-[14px] leading-relaxed text-stone-800 focus:border-brand-700 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-[#0D1219] dark:text-slate-200"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#ECE9E0] bg-[#FAF9F6] px-6 py-4 dark:border-slate-800 dark:bg-[#10151C]">
          <a
            href="https://gemini.google.com/app"
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-[14px] font-semibold text-brand-700 hover:underline dark:text-sky-400"
          >
            <span>打开 Gemini 网页版粘贴对话</span>
            <ExternalLink className="h-4 w-4" />
          </a>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-[#D8D4C8] bg-white px-4 py-2 text-[14px] font-medium text-stone-700 hover:bg-stone-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
            >
              关闭
            </button>
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-brand-700 px-5 py-2 text-[14px] font-semibold text-white hover:bg-brand-800 dark:bg-sky-600 dark:hover:bg-sky-500"
            >
              {copiedLocal ? <Check className="h-4 w-4 text-emerald-300" /> : <Copy className="h-4 w-4" />}
              <span>{copiedLocal ? '已复制到剪贴板' : '复制完整 Prompt'}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
