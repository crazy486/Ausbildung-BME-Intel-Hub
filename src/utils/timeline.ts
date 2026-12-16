export interface PrepTimelineMetrics {
  startDateStr: string;
  b1TargetDateStr: string;
  b2TargetDateStr: string;
  gradTargetDateStr: string;
  daysElapsed: number;
  daysToB1: number;
  daysToB2: number;
  daysToGrad: number;
  currentMonthIndex: number;
  progressPercent: number;
  currentPhaseLabel: string;
}

function formatDateYMD(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function parseLocalDate(ymd: string): Date {
  const parts = ymd.split('-').map((n) => Number(n));
  if (parts.length === 3 && !parts.some((n) => Number.isNaN(n))) {
    return new Date(parts[0], parts[1] - 1, parts[2]);
  }
  const now = new Date();
  return new Date(now.getFullYear(), now.getMonth(), now.getDate());
}

function addMonths(base: Date, months: number): Date {
  const target = new Date(base.getFullYear(), base.getMonth() + months, base.getDate());
  return target;
}

export function getDefaultStartDate(): string {
  const now = new Date();
  return formatDateYMD(new Date(now.getFullYear(), now.getMonth(), 1));
}

export function calculateTimelineMetrics(startDateStr: string): PrepTimelineMetrics {
  const start = parseLocalDate(startDateStr);
  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());

  // 第 10 个月末考出 B1，第 14 个月末考出 B2，第 18 个月末毕业赴德
  const b1Date = addMonths(start, 10);
  const b2Date = addMonths(start, 14);
  const gradDate = addMonths(start, 18);

  const msPerDay = 1000 * 60 * 60 * 24;
  const totalDays = Math.max(1, Math.round((gradDate.getTime() - start.getTime()) / msPerDay));
  const daysElapsed = Math.round((today.getTime() - start.getTime()) / msPerDay);
  const daysToB1 = Math.round((b1Date.getTime() - today.getTime()) / msPerDay);
  const daysToB2 = Math.round((b2Date.getTime() - today.getTime()) / msPerDay);
  const daysToGrad = Math.round((gradDate.getTime() - today.getTime()) / msPerDay);

  const clampedElapsed = Math.max(0, Math.min(totalDays, daysElapsed));
  const progressPercent = Math.round((clampedElapsed / totalDays) * 1000) / 10;
  const currentMonthIndex = Math.max(1, Math.min(18, Math.floor(Math.max(0, daysElapsed) / 30.4) + 1));

  let currentPhaseLabel = 'M1–M6：德语 A1→A2 零基础筑基期';
  if (daysElapsed < 0) {
    currentPhaseLabel = '待启动：请确认 18 个月备战起点';
  } else if (daysToB1 > 0 && currentMonthIndex > 6) {
    currentPhaseLabel = 'M7–M10：冲刺德语 B1 考位 & 锁定直投目标库';
  } else if (daysToB1 <= 0 && daysToB2 > 0) {
    currentPhaseLabel = 'M11–M14：秋招网申面试高峰 & 德语 B2 攻坚期';
  } else if (daysToB2 <= 0 && daysToGrad > 0) {
    currentPhaseLabel = 'M15–M18：换正式合同 · Auslandsportal 递签与行前准备';
  } else if (daysToGrad <= 0) {
    currentPhaseLabel = 'M18+：18 个月备战周期圆满收官 · 赴德入职';
  }

  return {
    startDateStr: formatDateYMD(start),
    b1TargetDateStr: formatDateYMD(b1Date),
    b2TargetDateStr: formatDateYMD(b2Date),
    gradTargetDateStr: formatDateYMD(gradDate),
    daysElapsed,
    daysToB1,
    daysToB2,
    daysToGrad,
    currentMonthIndex,
    progressPercent,
    currentPhaseLabel,
  };
}
