import { DiffLineOp } from '../types/intel';

/**
 * 纯前端轻量 LCS（最长公共子序列）行级 Diff 引擎：
 * 支持用户在「政策历史档案」中选择同一信息源的【任意两个历史日期】实时计算逐行红删绿增差异。
 */
export function computeLineDiff(oldText: string, newText: string): {
  ops: DiffLineOp[];
  addedCount: number;
  removedCount: number;
} {
  const a = oldText ? oldText.split(/\r?\n/) : [];
  const b = newText ? newText.split(/\r?\n/) : [];
  const n = a.length;
  const m = b.length;

  // 防御超大文本矩阵爆炸（快照通常 < 400 行）
  if (n * m > 250000) {
    const oldSet = new Set(a);
    const newSet = new Set(b);
    const fallbackOps: DiffLineOp[] = [];
    let removedCount = 0;
    let addedCount = 0;
    a.forEach((line) => {
      if (!newSet.has(line)) {
        fallbackOps.push({ type: 'removed', text: line });
        removedCount++;
      }
    });
    b.forEach((line) => {
      if (oldSet.has(line)) {
        fallbackOps.push({ type: 'unchanged', text: line });
      } else {
        fallbackOps.push({ type: 'added', text: line });
        addedCount++;
      }
    });
    return { ops: fallbackOps, addedCount, removedCount };
  }

  const dp: Uint16Array[] = Array.from({ length: n + 1 }, () => new Uint16Array(m + 1));
  for (let i = n - 1; i >= 0; i--) {
    for (let j = m - 1; j >= 0; j--) {
      if (a[i] === b[j]) {
        dp[i][j] = dp[i + 1][j + 1] + 1;
      } else {
        dp[i][j] = dp[i + 1][j] >= dp[i][j + 1] ? dp[i + 1][j] : dp[i][j + 1];
      }
    }
  }

  const ops: DiffLineOp[] = [];
  let addedCount = 0;
  let removedCount = 0;
  let i = 0;
  let j = 0;

  while (i < n && j < m) {
    if (a[i] === b[j]) {
      ops.push({ type: 'unchanged', text: a[i] });
      i++;
      j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      ops.push({ type: 'removed', text: a[i] });
      removedCount++;
      i++;
    } else {
      ops.push({ type: 'added', text: b[j] });
      addedCount++;
      j++;
    }
  }
  while (i < n) {
    ops.push({ type: 'removed', text: a[i] });
    removedCount++;
    i++;
  }
  while (j < m) {
    ops.push({ type: 'added', text: b[j] });
    addedCount++;
    j++;
  }

  return { ops, addedCount, removedCount };
}
