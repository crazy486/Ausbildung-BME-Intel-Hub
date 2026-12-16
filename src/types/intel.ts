export type ViewTab = 'overview' | 'portals' | 'jobs' | 'policies' | 'crm';

export interface ResourceItem {
  id: string;
  zh_name: string;
  de_name: string;
  url: string;
  secondary_url?: string;
  usage: string;
  bme_tip?: string;
  tags: string[];
  is_official: boolean;
  is_free: boolean;
}

export interface ResourceCategory {
  id: string;
  order: number;
  zh_title: string;
  de_title: string;
  description: string;
  items: ResourceItem[];
}

export interface ResourcesPayload {
  meta: {
    version: string;
    updated_at: string;
    total_categories: number;
    total_resources: number;
    principle: string;
  };
  categories: ResourceCategory[];
}

export type JobCategory = 'MTR' | 'MTL' | 'OTA-ATA' | '医械工业' | '护理' | '其他';
export type StipendStatus = 'safe' | 'verify' | 'risk';
export type DataOrigin = 'sample' | 'live';

export interface JobItem {
  id: string;
  refnr?: string;
  data_origin: DataOrigin;
  ai_status: string;
  title_de: string;
  title_zh: string;
  employer: string;
  employer_zh?: string;
  city: string;
  state: string;
  start_date: string;
  published_at: string;
  url: string;
  keyword_hit?: string;
  category: JobCategory;
  is_public_or_major: boolean;
  bme_match_score: number;
  estimated_brutto_eur: number | null;
  stipend_status: StipendStatus;
  stipend_safety_note: string;
  zh_summary: string;
  german_req_hint?: string;
  raw_snippet_de?: string;
}

export interface JobsPayload {
  meta: {
    updated_at: string;
    data_mode: string;
    data_mode_label: string;
    source_api: string;
    ai_engine: string;
    total_count: number;
    live_count: number;
    sample_count: number;
    redline_brutto_eur: number;
    redline_netto_eur: number;
  };
  jobs: JobItem[];
}

export type RiskLevel = 'high' | 'medium' | 'low';

export interface PolicySource {
  id: string;
  zh_name: string;
  de_name: string;
  url: string;
  focus_metric: string;
  last_checked_at: string;
  last_status: string;
  content_hash: string;
}

export interface PolicyUpdateItem {
  id: string;
  source_id: string;
  source_name: string;
  source_url: string;
  detected_at: string;
  risk_level: RiskLevel;
  data_origin: 'sample_baseline' | 'live_diff' | string;
  ai_status: string;
  zh_title: string;
  zh_change_summary: string;
  bme_impact_assessment: string;
  action_required: string;
  diff_preview?: string;
}

export interface PolicyPayload {
  meta: {
    last_checked_at: string;
    overall_status: 'normal' | 'changed' | string;
    overall_status_label: string;
    redline_brutto_eur: number;
    redline_netto_eur: number;
    budget_rmb_range: string;
    data_mode: string;
  };
  sources: PolicySource[];
  updates: PolicyUpdateItem[];
}

export const CRM_STAGES = [
  '待研究',
  '准备文书',
  '已投递',
  '面试中',
  'Offer / 拒信',
] as const;

export type CrmStage = (typeof CRM_STAGES)[number];

export interface CrmItem {
  id: string;
  jobId: string;
  title_de: string;
  title_zh: string;
  employer: string;
  city: string;
  state: string;
  category: JobCategory;
  url: string;
  stage: CrmStage;
  languageNote: string;
  confirmedBruttoEur: number | null;
  notes: string;
  dataOrigin: DataOrigin | 'manual';
  addedAt: string;
  updatedAt: string;
}
