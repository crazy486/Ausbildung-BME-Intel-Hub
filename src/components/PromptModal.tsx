import React, { useEffect, useState } from 'react';
import { Check, Copy, ExternalLink, Sparkles, X } from 'lucide-react';
import { JobItem } from '../types/intel';
import { PrepTimelineMetrics } from '../utils/timeline';
import { buildJobGeminiPrompt, JobPromptMode } from '../utils/prompts';

interface PromptModalProps {
  job: JobItem | null;
  timeline: PrepTimelineMetrics;
  onClose: () => void;
  onCopied: (msg: string) => void;
}

const MODE_OPTIONS: { id: JobPromptMode; label: string; desc: string }[] = [
  { id: 'full_bundle', label: '动机信 + 5问面试包', desc: '一次性生成德语 Anschreiben 与核心面试攻防模板' },
  { id: 'anschreiben', label: '专攻德语 Anschreiben', desc: 'DIN 5008 标准一页纸动机信，深度化解本科高学历顾虑' },
  { id: 'interview', label: '模拟德国 HR 面试', desc: '6 道高频追问 + B2 口语高分回答 + 反问雇主清单' },
  { id: 'hr_inquiry', label: '投递前德语问询邮件', desc: '礼貌确认国际直申、B1/B2 递交节点及首年 ≥1,048€ 津贴' },
];

export const PromptModal: React.FC<PromptModalProps> = ({ job, timeline, onClose, onCopied }) => {
  const [mode, setMode] = useState<JobPromptMode>('full_bundle');
  const [text, setText] = useState('');
  const [copiedLocal, setCopiedLocal] = useState(false);

  useEffect(() => {
    if (job) {
      setText(buildJobGeminiPrompt(job, timeline, mode));
      setCopiedLocal(false);
    }
  }, [job, timeline, mode]);

  if (!job) return null;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedLocal(true);
      onCopied(`已复制「${job.employer}」定制 Prompt，可直接粘贴至 Gemini 网页版`);
      setTimeout(() => setCopiedLocal(false), 2000);
    } catch {
      onCopied('浏览器剪贴板受限，请手动全选文本框复制');
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="prompt-modal-title"
    >
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-sky-700">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Gemini 个人订阅协作提示词生成器</span>
            </div>
            <h3 id="prompt-modal-title" className="mt-1 text-base font-bold text-slate-900">
              {job.title_de}
            </h3>
            <p className="text-xs text-slate-500">
              {job.employer} · {job.city} ({job.state}) · {job.title_zh}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="关闭弹窗"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Mode Selector */}
        <div className="border-b border-slate-200 bg-slate-50 px-5 py-3">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {MODE_OPTIONS.map((opt) => {
              const active = mode === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setMode(opt.id)}
                  className={`rounded-lg border px-2.5 py-2 text-left transition ${
                    active
                      ? 'border-slate-900 bg-slate-900 text-white shadow-sm'
                      : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300'
                  }`}
                >
                  <div className="text-xs font-semibold">{opt.label}</div>
                  <div className={`mt-0.5 line-clamp-1 text-[10px] ${active ? 'text-slate-300' : 'text-slate-400'}`}>
                    {opt.desc}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Editable Prompt Content */}
        <div className="flex-1 overflow-y-auto p-5">
          <label className="mb-1.5 block text-xs font-medium text-slate-600">
            可在此直接微调你的个人课程或实验经历，点击下方按钮一键复制：
          </label>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={15}
            className="w-full rounded-xl border border-slate-300 bg-slate-50/70 p-3.5 font-mono text-xs leading-relaxed text-slate-800 focus:border-slate-900 focus:bg-white focus:outline-none"
          />
        </div>

        {/* Footer */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50 px-5 py-3.5">
          <a
            href="https://gemini.google.com/app"
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600 hover:text-slate-900"
          >
            <span>打开 Gemini 网页版粘贴对话</span>
            <ExternalLink className="h-3.5 w-3.5" />
          </a>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              关闭
            </button>
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              {copiedLocal ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
              <span>{copiedLocal ? '已复制到剪贴板' : '复制完整 Prompt'}</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
