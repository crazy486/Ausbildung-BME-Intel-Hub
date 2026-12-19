export type ViewTab = 'overview' | 'docs' | 'archive' | 'jobs' | 'portals';

// ============================================================================
// 1. 官方一手元文件库（Document Hub）类型契约
// ============================================================================
export type DocCategory = 'visa_16a' | 'salary_tarif' | 'beruf_anerkennung' | 'long_term_horizon';
export type MetricTone = 'brand' | 'safe' | 'warn';
export type RiskLevel = 'high' | 'medium' | 'low';

export interface DocKeyMetric {
  label: string;
  value: string;
  sub: string;
  tone: MetricTone;
}

export interface DocUpdateSummary {
  updated_at: string;
  previous_version_date: string;
  current_version_date: string;
  risk_level: RiskLevel;
  change_count: number;
  zh_headline: string;
  zh_impact_points: string[];
}

export interface DocChecklistItem {
  id: string;
  text: string;
}

export interface DocTableData {
  headers: string[];
  rows: string[][];
}

export interface DocSection {
  id: string;
  zh_heading: string;
  de_heading: string;
  zh_digest: string;
  zh_bullets: string[];
  de_verbatim: string;
  table_data?: DocTableData;
}

export interface DocDiffBlock {
  section_title: string;
  change_type: 'modified' | 'added' | 'removed' | 'unchanged';
  impact_tag?: string;
  old_de?: string;
  new_de?: string;
  old_zh?: string;
  new_zh?: string;
}

export interface OfficialDocSummary {
  id: string;
  category: DocCategory;
  category_label: string;
  order: number;
  zh_title: string;
  de_title: string;
  issuing_authority: string;
  official_url: string;
  statutory_url: string;
  archived_pdf_path: string;
  archived_txt_path: string;
  fetch_mode: 'auto_live' | 'curated_waf_shielded' | string;
  fetch_mode_label: string;
  version_tag: string;
  last_verified_at: string;
  content_hash: string;
  key_metrics: DocKeyMetric[];
  update_summary: DocUpdateSummary;
  section_count: number;
  diff_count: number;
}

export interface OfficialDocFull extends OfficialDocSummary {
  issuing_authority_de: string;
  checklist: DocChecklistItem[];
  sections: DocSection[];
  diff_blocks: DocDiffBlock[];
  available_archive_dates: string[];
}

export interface DocsIndexPayload {
  meta: {
    version: string;
    updated_at: string;
    total_documents: number;
    redline_brutto_eur: number;
    redline_netto_eur: number;
    redline_netto_upper_eur: number;
    budget_rmb_range: string;
  };
  documents: OfficialDocSummary[];
}

// ============================================================================
// 2. 多版本政策历史档案馆（Policy Archive）类型契约
// ============================================================================
export interface DiffLineOp {
  type: 'added' | 'removed' | 'unchanged';
  text: string;
}

export interface ArchiveVersionMeta {
  date: string;
  version_label: string;
  risk_level: RiskLevel;
  content_hash: string;
  summary_zh: string;
  snapshot_path: string;
}

export interface ArchiveSourceItem {
  id: string;
  doc_id: string;
  category: DocCategory;
  category_label: string;
  zh_name: string;
  de_name: string;
  official_url: string;
  watch_url: string;
  focus_metric: string;
  fetch_mode: string;
  fetch_mode_label: string;
  latest_date: string;
  latest_hash: string;
  version_count: number;
  versions: ArchiveVersionMeta[];
}

export interface ArchiveSnapshotFull {
  source_id: string;
  source_name: string;
  source_de_name: string;
  official_url: string;
  statutory_url?: string;
  date: string;
  version_label: string;
  risk_level: RiskLevel;
  content_hash: string;
  previous_date: string | null;
  summary_zh: string;
  bme_impact_zh: string;
  raw_text: string;
  diff_from_previous: DiffLineOp[];
  unified_diff: string;
}

export interface PolicyUpdateItem {
  id: string;
  source_id: string;
  doc_id?: string;
  source_name: string;
  source_url: string;
  detected_at: string;
  date?: string;
  previous_date?: string | null;
  risk_level: RiskLevel;
  data_origin: string;
  ai_status: string;
  zh_title: string;
  zh_change_summary: string;
  bme_impact_assessment: string;
  action_required: string;
  diff_preview?: string;
}

export interface ArchiveIndexPayload {
  meta: {
    version: string;
    updated_at: string;
    total_sources: number;
    total_snapshots: number;
    total_change_events: number;
  };
  sources: ArchiveSourceItem[];
  events: PolicyUpdateItem[];
}

export interface PolicySource {
  id: string;
  doc_id?: string;
  category?: string;
  zh_name: string;
  de_name: string;
  url: string;
  watch_url?: string;
  focus_metric: string;
  fetch_mode?: string;
  last_checked_at: string;
  last_status: string;
  content_hash: string;
  version_count?: number;
}

export interface PolicyPayload {
  meta: {
    last_checked_at: string;
    overall_status: string;
    overall_status_label: string;
    redline_brutto_eur: number;
    redline_netto_eur: number;
    redline_netto_upper_eur?: number;
    budget_rmb_range: string;
    data_mode: string;
  };
  sources: PolicySource[];
  updates: PolicyUpdateItem[];
}

// ============================================================================
// 3. 全量双语 BME 岗位雷达（Job Radar）类型契约
// ============================================================================
export type JobCategory = 'MTR' | 'MTL' | 'OTA-ATA' | '医械工业' | '护理' | '其他';
export type StipendStatus = 'safe' | 'verify' | 'risk';
export type RedlineStatus = 'high_safe' | 'marginal_safe' | 'below_redline' | 'unverified';
export type SalarySource = 'stated' | 'tariff_reference' | 'unverified';
export type InstitutionType =
  | 'uniklinik'
  | 'public_hospital'
  | 'group_or_church_hospital'
  | 'medtech_giant'
  | 'medtech_sme'
  | 'other_healthcare';

export interface ScoreBreakdown {
  track_fit: number;
  employer_tier: number;
  salary_certainty: number;
  intake_and_perks: number;
}

export interface JobItem {
  id: string;
  refnr: string;
  detail_shard: string;
  data_origin: 'live';
  status: 'active' | 'expired';
  is_new_7d?: boolean;
  ai_status: string;
  title_de: string;
  title_zh: string;
  beruf_de?: string;
  employer: string;
  employer_zh: string;
  institution_type: InstitutionType;
  institution_label: string;
  is_public_or_major: boolean;
  plz: string;
  city: string;
  city_zh: string;
  state: string;
  state_zh: string;
  location_de: string;
  location_zh: string;
  start_date: string;
  published_at: string;
  first_seen_at?: string;
  last_seen_at?: string;
  url: string;
  ba_url?: string;
  category: JobCategory;
  bme_match_score: number;
  score_breakdown?: ScoreBreakdown;
  salary_source: SalarySource;
  salary_source_label: string;
  tariff_label: string;
  y1_brutto_eur: number | null;
  y2_brutto_eur: number | null;
  y3_brutto_eur: number | null;
  estimated_brutto_eur: number | null;
  estimated_netto_eur: number | null;
  redline_margin_eur: number | null;
  redline_status: RedlineStatus;
  stipend_status: StipendStatus;
  stipend_safety_note: string;
  has_dorm: boolean;
  perk_tags: string[];
  zh_summary: string;
  german_req_hint?: string;
  raw_snippet_de?: string;
}

export interface JobDetailRecord {
  id: string;
  refnr: string;
  intake_label_zh: string;
  zh_duties: string[];
  zh_requirements: string[];
  zh_perks: string[];
  degree_code: string;
  stated_evidence_de: string;
  full_description_de: string;
}

export interface JobsPayload {
  meta: {
    version?: string;
    updated_at: string;
    data_mode: string;
    data_mode_label: string;
    source_api: string;
    detail_api?: string;
    ai_engine: string;
    total_count: number;
    active_count?: number;
    live_count: number;
    expired_count?: number;
    sample_count: number;
    new_last_7d_count?: number;
    stated_salary_count?: number;
    tariff_salary_count?: number;
    dorm_count?: number;
    category_counts?: Record<string, number>;
    redline_brutto_eur: number;
    redline_netto_eur: number;
  };
  jobs: JobItem[];
}

// ============================================================================
// 4. 官方源门户与本地投递 CRM 类型契约
// ============================================================================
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
  related_doc_id?: string;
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
  dataOrigin: 'live' | 'manual' | 'sample';
  addedAt: string;
  updatedAt: string;
}
