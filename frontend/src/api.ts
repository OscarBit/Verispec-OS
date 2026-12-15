import type { AppConfiguration, ConversionJob, ConvertResult, FormatCapability, MediaCategory } from "./types";

async function parseError(res: Response): Promise<string> {
  try {
    const data = (await res.json()) as { detail?: string };
    if (typeof data.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
  } catch {
    // Fallback to status text
  }
  return `Request failed (${res.status})`;
}

export async function fetchCapabilities(): Promise<FormatCapability[]> {
  const res = await fetch("/api/capabilities");
  if (!res.ok) throw new Error(await parseError(res));
  return (await res.json()) as FormatCapability[];
}

export async function fetchConfig(): Promise<AppConfiguration> {
  const res = await fetch("/api/config");
  if (!res.ok) throw new Error(await parseError(res));
  return (await res.json()) as AppConfiguration;
}

export async function updateConfig(config: AppConfiguration): Promise<AppConfiguration> {
  const res = await fetch("/api/config", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(config),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return (await res.json()) as AppConfiguration;
}

export async function convertFile(params: {
  category: MediaCategory;
  targetFormat: string;
  quality: number;
  file: File;
}): Promise<ConvertResult> {
  const form = new FormData();
  form.append("category", params.category);
  form.append("target_format", params.targetFormat);
  form.append("quality", String(params.quality));
  form.append("file", params.file);

  const res = await fetch("/api/convert", { method: "POST", body: form });
  if (!res.ok) throw new Error(await parseError(res));
  const token = res.headers.get("X-Job-Token");
  if (!token) throw new Error("Missing X-Job-Token capability header.");
  const job = (await res.json()) as ConversionJob;
  return { job, token };
}

export async function downloadConvertedFile(
  jobId: string,
  token: string,
  filename: string
): Promise<void> {
  const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}/download`, {
    headers: { "X-Job-Token": token },
  });
  if (!res.ok) throw new Error(await parseError(res));
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
