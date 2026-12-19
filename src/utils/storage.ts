import { CRM_STAGES, CrmItem, CrmStage, JobCategory, JobItem } from '../types/intel';
import { getDefaultStartDate } from './timeline';

const STORAGE_KEYS = {
  PREP_START_DATE: 'bme_hub_prep_start_date_v1',
  READ_POLICY_IDS: 'bme_hub_read_policy_ids_v1',
  CRM_ITEMS: 'bme_hub_crm_items_v1',
  DOC_CHECKLIST_IDS: 'bme_hub_doc_checklist_v2',
  THEME_MODE: 'bme_hub_theme_mode_v2',
} as const;

const ALLOWED_JOB_CATEGORIES: JobCategory[] = ['MTR', 'MTL', 'OTA-ATA', '医械工业', '护理', '其他'];

export function loadPrepStartDate(): string {
  try {
    const saved = localStorage.getItem(STORAGE_KEYS.PREP_START_DATE);
    if (saved && /^\d{4}-\d{2}-\d{2}$/.test(saved)) {
      return saved;
    }
  } catch {
    // ignore private mode storage restrictions
  }
  return getDefaultStartDate();
}

export function savePrepStartDate(ymd: string): void {
  try {
    localStorage.setItem(STORAGE_KEYS.PREP_START_DATE, ymd);
  } catch {
    // ignore
  }
}

export function loadReadPolicyIds(): string[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.READ_POLICY_IDS);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === 'string') : [];
  } catch {
    return [];
  }
}

export function saveReadPolicyIds(ids: string[]): void {
  try {
    localStorage.setItem(STORAGE_KEYS.READ_POLICY_IDS, JSON.stringify(Array.from(new Set(ids))));
  } catch {
    // ignore
  }
}

export function loadCrmItems(): CrmItem[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.CRM_ITEMS);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item): item is CrmItem => Boolean(item && typeof item.id === 'string'));
  } catch {
    return [];
  }
}

export function saveCrmItems(items: CrmItem[]): void {
  try {
    localStorage.setItem(STORAGE_KEYS.CRM_ITEMS, JSON.stringify(items));
  } catch {
    // ignore
  }
}

export function loadDocChecklistIds(): string[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.DOC_CHECKLIST_IDS);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.filter((x): x is string => typeof x === 'string') : [];
  } catch {
    return [];
  }
}

export function saveDocChecklistIds(ids: string[]): void {
  try {
    localStorage.setItem(STORAGE_KEYS.DOC_CHECKLIST_IDS, JSON.stringify(Array.from(new Set(ids))));
  } catch {
    // ignore
  }
}

export function loadThemeMode(): 'light' | 'dark' {
  try {
    const saved = localStorage.getItem(STORAGE_KEYS.THEME_MODE);
    if (saved === 'dark' || saved === 'light') return saved;
  } catch {
    // ignore
  }
  return 'light';
}

export function saveThemeMode(mode: 'light' | 'dark'): void {
  try {
    localStorage.setItem(STORAGE_KEYS.THEME_MODE, mode);
  } catch {
    // ignore
  }
}

export function createCrmItemFromJob(job: JobItem): CrmItem {
  const now = new Date().toISOString();
  return {
    id: `CRM-${job.id}`,
    jobId: job.id,
    title_de: job.title_de,
    title_zh: job.title_zh,
    employer: `${job.employer}（${job.employer_zh}）`,
    city: `${job.city} (${job.city_zh})`,
    state: `${job.state} (${job.state_zh})`,
    category: job.category,
    url: job.url,
    stage: '待研究',
    languageNote: job.german_req_hint || 'M10 考出 B1 网申 -> M14 考出 B2 换正式合同',
    confirmedBruttoEur: job.y1_brutto_eur ?? job.estimated_brutto_eur,
    notes: job.stipend_safety_note,
    dataOrigin: 'live',
    addedAt: now,
    updatedAt: now,
  };
}

export function downloadTextFile(filename: string, content: string, mimeType: string): void {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  URL.revokeObjectURL(url);
}

export function exportCrmToJson(items: CrmItem[]): void {
  const dateTag = new Date().toISOString().slice(0, 10);
  const payload = {
    app: 'Ausbildung-BME-Hub',
    exportedAt: new Date().toISOString(),
    count: items.length,
    items,
  };
  downloadTextFile(
    `ausbildung-bme-crm-${dateTag}.json`,
    JSON.stringify(payload, null, 2),
    'application/json;charset=utf-8'
  );
}

function escapeCsvCell(val: string | number | null | undefined): string {
  if (val === null || val === undefined) return '';
  const str = String(val);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function exportCrmToCsv(items: CrmItem[]): void {
  const headers = [
    'id',
    'jobId',
    'stage',
    'category',
    'title_de',
    'title_zh',
    'employer',
    'city',
    'state',
    'confirmedBruttoEur',
    'languageNote',
    'url',
    'notes',
    'dataOrigin',
    'addedAt',
    'updatedAt',
  ];

  const rows = items.map((item) =>
    [
      item.id,
      item.jobId,
      item.stage,
      item.category,
      item.title_de,
      item.title_zh,
      item.employer,
      item.city,
      item.state,
      item.confirmedBruttoEur ?? '',
      item.languageNote,
      item.url,
      item.notes,
      item.dataOrigin,
      item.addedAt,
      item.updatedAt,
    ]
      .map(escapeCsvCell)
      .join(',')
  );

  // 添加 UTF-8 BOM (\uFEFF) 确保 Excel 打开中德双语与欧元符号不乱码
  const csvContent = '\uFEFF' + [headers.join(','), ...rows].join('\r\n');
  const dateTag = new Date().toISOString().slice(0, 10);
  downloadTextFile(`ausbildung-bme-crm-${dateTag}.csv`, csvContent, 'text/csv;charset=utf-8');
}

function parseCsvRows(text: string): string[][] {
  const clean = text.replace(/^\uFEFF/, '');
  const rows: string[][] = [];
  let row: string[] = [];
  let current = '';
  let inQuotes = false;

  for (let i = 0; i < clean.length; i++) {
    const ch = clean[i];
    const next = clean[i + 1];

    if (inQuotes) {
      if (ch === '"' && next === '"') {
        current += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        current += ch;
      }
    } else {
      if (ch === '"') {
        inQuotes = true;
      } else if (ch === ',') {
        row.push(current);
        current = '';
      } else if (ch === '\r' && next === '\n') {
        row.push(current);
        rows.push(row);
        row = [];
        current = '';
        i++;
      } else if (ch === '\n') {
        row.push(current);
        rows.push(row);
        row = [];
        current = '';
      } else {
        current += ch;
      }
    }
  }
  if (current.length > 0 || row.length > 0) {
    row.push(current);
    rows.push(row);
  }
  return rows.filter((r) => r.some((cell) => cell.trim() !== ''));
}

export function parseImportedCrmFile(content: string, filename: string): CrmItem[] {
  const now = new Date().toISOString();

  if (filename.toLowerCase().endsWith('.csv')) {
    const rows = parseCsvRows(content);
    if (rows.length < 2) return [];
    const header = rows[0].map((h) => h.trim());
    const idx = (name: string) => header.indexOf(name);

    return rows.slice(1).map((cols, rowIdx): CrmItem => {
      const get = (name: string) => {
        const i = idx(name);
        return i >= 0 && i < cols.length ? cols[i].trim() : '';
      };
      const rawStage = get('stage') as CrmStage;
      const stage: CrmStage = (CRM_STAGES as readonly string[]).includes(rawStage) ? rawStage : '待研究';
      const rawCat = get('category') as JobCategory;
      const category: JobCategory = ALLOWED_JOB_CATEGORIES.includes(rawCat) ? rawCat : '其他';
      const eurStr = get('confirmedBruttoEur');
      const eurNum = eurStr ? Number(eurStr) : null;

      return {
        id: get('id') || `CRM-IMPORT-${Date.now()}-${rowIdx}`,
        jobId: get('jobId') || `IMPORT-${rowIdx}`,
        stage,
        category,
        title_de: get('title_de') || 'Unbenannte Ausbildungsstelle',
        title_zh: get('title_zh') || '导入的双元制岗位',
        employer: get('employer') || 'Unbekannter Arbeitgeber',
        city: get('city') || 'Deutschland',
        state: get('state') || 'Deutschland',
        confirmedBruttoEur: eurNum !== null && !Number.isNaN(eurNum) ? eurNum : null,
        languageNote: get('languageNote'),
        url: get('url') || 'https://www.arbeitsagentur.de/jobsuche',
        notes: get('notes'),
        dataOrigin: (get('dataOrigin') as CrmItem['dataOrigin']) || 'manual',
        addedAt: get('addedAt') || now,
        updatedAt: get('updatedAt') || now,
      };
    });
  }

  // JSON 导入解析（兼容 `{ items: [...] }` 或直接 `[...]`）
  const parsed = JSON.parse(content.replace(/^\uFEFF/, ''));
  const rawList: unknown[] = Array.isArray(parsed)
    ? parsed
    : parsed && typeof parsed === 'object' && Array.isArray((parsed as { items?: unknown[] }).items)
      ? (parsed as { items: unknown[] }).items
      : [];

  return rawList
    .filter((item): item is Record<string, unknown> => Boolean(item && typeof item === 'object'))
    .map((item, idxNum): CrmItem => {
      const rawStage = String(item.stage || '待研究') as CrmStage;
      const stage: CrmStage = (CRM_STAGES as readonly string[]).includes(rawStage) ? rawStage : '待研究';
      const rawCat = String(item.category || '其他') as JobCategory;
      const category: JobCategory = ALLOWED_JOB_CATEGORIES.includes(rawCat) ? rawCat : '其他';
      const rawEur = item.confirmedBruttoEur;
      const confirmedBruttoEur =
        typeof rawEur === 'number' && !Number.isNaN(rawEur)
          ? rawEur
          : typeof rawEur === 'string' && rawEur.trim() !== '' && !Number.isNaN(Number(rawEur))
            ? Number(rawEur)
            : null;

      return {
        id: String(item.id || `CRM-JSON-${Date.now()}-${idxNum}`),
        jobId: String(item.jobId || item.id || `JSON-${idxNum}`),
        title_de: String(item.title_de || 'Ausbildungsstelle'),
        title_zh: String(item.title_zh || '双元制岗位'),
        employer: String(item.employer || 'Arbeitgeber'),
        city: String(item.city || 'Deutschland'),
        state: String(item.state || 'Deutschland'),
        category,
        url: String(item.url || 'https://www.arbeitsagentur.de/jobsuche'),
        stage,
        languageNote: String(item.languageNote || ''),
        confirmedBruttoEur,
        notes: String(item.notes || ''),
        dataOrigin: (item.dataOrigin as CrmItem['dataOrigin']) || 'manual',
        addedAt: String(item.addedAt || now),
        updatedAt: String(item.updatedAt || now),
      };
    });
}
