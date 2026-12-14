export type MediaCategory = "images" | "documents" | "audio" | "video";
export type TabKey = MediaCategory | "configuration";

export interface FormatCapability {
  category: MediaCategory;
  enabled: boolean;
  formats: string[];
  supported_pairs: Record<string, string[]>;
}

export interface AppConfiguration {
  max_file_size_mb: number;
  temp_ttl_seconds: number;
  delete_after_download: boolean;
}

export interface ConversionJob {
  job_id: string;
  category: MediaCategory;
  source_format: string;
  target_format: string;
  file_size_bytes: number;
  output_filename: string | null;
  output_size_bytes: number | null;
  status: string;
  error_message: string | null;
  created_at: string;
  expires_at: string;
}

export interface ConvertResult {
  job: ConversionJob;
  token: string;
}
