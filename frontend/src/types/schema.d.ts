// Auto-generated from Pydantic Models - Type-Safe Bridge v.5.2
// Generated at: 1774444055.1971304
// Do not edit manually - run generate_types.py to regenerate

export interface PaperMetadata {
  id: number;
  source_id: number;
  file_hash: string;
  title?: string;
  authors?: string;
  publication_year?: number;
  journal_name?: string;
  doi?: string;
  volume?: string;
  issue?: string;
  pages?: string;
  citation_count?: number;
  journal_impact_factor?: number;
  abstract?: string;
  keywords?: string;
  methodology?: string;
  findings?: string;
  conclusions?: string;
  status?: string;
  processing_log?: string;
}

export interface ExperimentalContext {
  id: number;
  source_id?: number;
  kg_id?: number;
  treatment_entity_id?: number;
  sample_size?: number;
  p_value?: number;
  statistical_method?: string;
  reproducibility_score?: number;
  control_condition?: string;
  treatment_intensity?: string;
  experimental_design?: string;
}

export interface SroData {
  id: number;
  project_id: number;
  source_id?: number;
  chunk_id?: number;
  subject_entity_id: number;
  object_entity_id: number;
  relation?: string;
  causal_direction?: string;
  impact_intensity?: string;
  confidence_score?: number;
  raw_evidence?: string;
  page_num?: number;
  created_at?: string;
}

export interface SourceData {
  id: number;
  user_id: number;
  project_id: number;
  plugin_id?: number;
  file_hash?: string;
  filename?: string;
  file_path?: string;
  category?: string;
  metadata_json?: string;
  total_chunks?: number;
  processed_chunks?: number;
  status?: string;
  error_msg?: string;
  last_processed_at?: string;
  created_at?: string;
}

export interface ProjectData {
  id: number;
  user_id: number;
  org_id?: number;
  project_name: string;
  objective?: string;
  settings_json?: string;
  status?: string;
  created_at?: string;
  document_count?: number;
}

export interface UserData {
  id: number;
  org_id?: number;
  username: string;
  full_name?: string;
  email?: string;
  role?: string;
  status?: string;
  created_at?: string;
  updated_at?: string;
}

export interface ChatMessage {
  id: number;
  thread_id: number;
  role: string;
  content: string;
  references_json?: string;
  created_at?: string;
}

export interface ChatThread {
  id: number;
  project_id: number;
  title?: string;
  created_at?: string;
}

export interface PaperListResponse {
  status?: string;
  data: string[];
}

export interface SourceListResponse {
  status?: string;
  data: string[];
}

export interface ProjectListResponse {
  status?: string;
  data: string[];
}

export interface UserResponse {
  status?: string;
  data: string;
}

export interface ChatThreadResponse {
  status?: string;
  data: string[];
}

export interface ChatMessageResponse {
  status?: string;
  data: string[];
}

export interface SourceWithPaper {
  id: number;
  user_id: number;
  project_id: number;
  plugin_id?: number;
  file_hash?: string;
  filename?: string;
  file_path?: string;
  category?: string;
  metadata_json?: string;
  total_chunks?: number;
  processed_chunks?: number;
  status?: string;
  error_msg?: string;
  last_processed_at?: string;
  created_at?: string;
  project_name?: string;
  ai_title?: string;
  ai_authors?: string;
  ai_year?: number;
  ai_summary?: string;
}

export interface SourceWithPaperResponse {
  status?: string;
  data: string[];
}

export interface ProjectTree {
  id: number;
  user_id: number;
  org_id?: number;
  project_name: string;
  objective?: string;
  settings_json?: string;
  status?: string;
  created_at?: string;
  sources?: string[];
}

export interface ProjectTreeResponse {
  status?: string;
  data: string[];
}

export interface TaskRequest {
  task_type: string;
  user_id: number;
  project_id: number;
  parameters?: string;
  priority?: string;
  metadata?: string;
}

export interface TaskResponse {
  task_id: string;
  status: string;
  message: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  progress?: number;
  result?: string;
  error?: string;
}

export interface TaskListResponse {
  status?: string;
  data: string[];
}
