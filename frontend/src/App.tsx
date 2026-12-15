import React, { useEffect, useRef, useState } from "react";
import {
  convertFile,
  downloadConvertedFile,
  fetchCapabilities,
  fetchConfig,
  updateConfig,
} from "./api";
import type {
  AppConfiguration,
  ConvertResult,
  FormatCapability,
  MediaCategory,
  TabKey,
} from "./types";

const TABS: { key: TabKey; label: string }[] = [
  { key: "images", label: "Images" },
  { key: "documents", label: "Documents" },
  { key: "audio", label: "Audio" },
  { key: "video", label: "Video" },
  { key: "configuration", label: "Configuration" },
];

const DEFAULT_CAPABILITIES: FormatCapability[] = [
  {
    category: "images",
    enabled: true,
    formats: ["png", "heic", "jpeg", "webp", "bmp", "tiff"],
    supported_pairs: {
      png: ["heic", "jpeg", "webp", "bmp", "tiff"],
      heic: ["png", "jpeg", "webp", "bmp", "tiff"],
      jpeg: ["png", "heic", "webp", "bmp", "tiff"],
      webp: ["png", "heic", "jpeg", "bmp", "tiff"],
      bmp: ["png", "heic", "jpeg", "webp", "tiff"],
      tiff: ["png", "heic", "jpeg", "webp", "bmp"],
    },
  },
  {
    category: "documents",
    enabled: true,
    formats: ["md", "html", "txt", "pdf", "docx"],
    supported_pairs: {
      md: ["html", "txt", "pdf", "docx"],
      html: ["md", "txt", "pdf", "docx"],
      txt: ["md", "html", "pdf", "docx"],
      pdf: ["md", "html", "txt", "docx"],
      docx: ["md", "html", "txt", "pdf"],
    },
  },
  {
    category: "audio",
    enabled: true,
    formats: ["mp3", "wav", "flac", "ogg", "m4a"],
    supported_pairs: {
      mp3: ["wav", "flac", "ogg", "m4a"],
      wav: ["mp3", "flac", "ogg", "m4a"],
      flac: ["mp3", "wav", "ogg", "m4a"],
      ogg: ["mp3", "wav", "flac", "m4a"],
      m4a: ["mp3", "wav", "flac", "ogg"],
    },
  },
  {
    category: "video",
    enabled: true,
    formats: ["mp4", "webm", "mkv", "mov", "gif"],
    supported_pairs: {
      mp4: ["webm", "mkv", "mov", "gif"],
      webm: ["mp4", "mkv", "mov", "gif"],
      mkv: ["mp4", "webm", "mov", "gif"],
      mov: ["mp4", "webm", "mkv", "gif"],
      gif: ["mp4", "webm", "mkv", "mov"],
    },
  },
];

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function inferExtension(filename: string): string {
  const ext = filename.split(".").pop()?.toLowerCase() ?? "";
  if (ext === "jpg") return "jpeg";
  if (ext === "markdown") return "md";
  if (ext === "htm") return "html";
  if (ext === "tif") return "tiff";
  return ext;
}

export function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("images");
  const [capabilities, setCapabilities] = useState<FormatCapability[]>(DEFAULT_CAPABILITIES);
  const [config, setConfig] = useState<AppConfiguration>({
    max_file_size_mb: 100,
    temp_ttl_seconds: 300,
    delete_after_download: true,
  });
  const [draftConfig, setDraftConfig] = useState<AppConfiguration>(config);
  const [configSaved, setConfigSaved] = useState(false);
  const [configError, setConfigError] = useState<string | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [targetFormat, setTargetFormat] = useState<string>("heic");
  const [quality, setQuality] = useState<number>(85);
  const [dragOver, setDragOver] = useState(false);
  const [isConverting, setIsConverting] = useState(false);
  const [result, setResult] = useState<ConvertResult | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  useEffect(() => {
    void fetchCapabilities()
      .then(setCapabilities)
      .catch(() => {
        /* Fallback defaults remain active */
      });
    void fetchConfig()
      .then((cfg) => {
        setConfig(cfg);
        setDraftConfig(cfg);
      })
      .catch(() => {
        /* Fallback defaults remain active */
      });
  }, []);

  const currentCapability = capabilities.find((c) => c.category === activeTab);
  const inferredSource = selectedFile ? inferExtension(selectedFile.name) : "";
  const validTargets =
    currentCapability?.supported_pairs[inferredSource] ??
    currentCapability?.formats.filter((f) => f !== inferredSource) ??
    [];

  function selectTab(next: TabKey) {
    setActiveTab(next);
    setSelectedFile(null);
    setResult(null);
    setErrorMsg(null);
    const cap = capabilities.find((c) => c.category === next);
    if (cap && cap.formats.length > 1) {
      setTargetFormat(cap.formats[1]);
    }
  }

  function handleTabKeyDown(e: React.KeyboardEvent, idx: number) {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    e.preventDefault();
    const nextIdx =
      e.key === "ArrowRight" ? (idx + 1) % TABS.length : (idx - 1 + TABS.length) % TABS.length;
    const nextTab = TABS[nextIdx].key;
    selectTab(nextTab);
    tabRefs.current[nextTab]?.focus();
  }

  function handleFileSelection(file: File | null) {
    setResult(null);
    setErrorMsg(null);
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (file.size === 0) {
      setErrorMsg("Selected file is empty (0 bytes).");
      setSelectedFile(null);
      return;
    }
    const maxBytes = config.max_file_size_mb * 1024 * 1024;
    if (file.size > maxBytes) {
      setErrorMsg(
        `File (${formatBytes(file.size)}) exceeds the configured ${config.max_file_size_mb} MB limit.`
      );
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
    const src = inferExtension(file.name);
    const nextTargets =
      currentCapability?.supported_pairs[src] ??
      currentCapability?.formats.filter((f) => f !== src) ??
      [];
    if (nextTargets.length > 0) {
      setTargetFormat(nextTargets[0]);
    }
  }

  async function handleConvert() {
    if (!selectedFile || activeTab === "configuration") return;
    setIsConverting(true);
    setErrorMsg(null);
    setResult(null);
    try {
      const converted = await convertFile({
        category: activeTab as MediaCategory,
        targetFormat,
        quality,
        file: selectedFile,
      });
      setResult(converted);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Conversion failed.");
    } finally {
      setIsConverting(false);
    }
  }

  async function handleDownload() {
    if (!result) return;
    try {
      const name = result.job.output_filename ?? `converted.${result.job.target_format}`;
      await downloadConvertedFile(result.job.job_id, result.token, name);
      if (config.delete_after_download) {
        setResult(null);
        setSelectedFile(null);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Download failed.");
    }
  }

  async function handleSaveConfig(e: React.FormEvent) {
    e.preventDefault();
    setConfigError(null);
    setConfigSaved(false);
    if (draftConfig.max_file_size_mb < 1 || draftConfig.max_file_size_mb > 2048) {
      setConfigError("Max file size must be between 1 and 2048 MB.");
      return;
    }
    if (draftConfig.temp_ttl_seconds < 30 || draftConfig.temp_ttl_seconds > 86400) {
      setConfigError("Temp file TTL must be between 30 and 86400 seconds.");
      return;
    }
    try {
      const saved = await updateConfig(draftConfig);
      setConfig(saved);
      setDraftConfig(saved);
      setConfigSaved(true);
    } catch (err) {
      setConfigError(err instanceof Error ? err.message : "Failed to save configuration.");
    }
  }

  return (
    <div>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true">
              U
            </span>
            <span>UniversalConverter</span>
          </div>

          <nav className="tablist" role="tablist" aria-label="Converter categories">
            {TABS.map((tab, idx) => (
              <button
                key={tab.key}
                ref={(el) => {
                  tabRefs.current[tab.key] = el;
                }}
                type="button"
                role="tab"
                id={`tab-${tab.key}`}
                aria-selected={activeTab === tab.key}
                tabIndex={activeTab === tab.key ? 0 : -1}
                className="tab-btn"
                onClick={() => selectTab(tab.key)}
                onKeyDown={(e) => handleTabKeyDown(e, idx)}
              >
                {tab.label}
              </button>
            ))}
          </nav>

          <div
            className="trust-pill"
            title="All conversions run locally on your machine with zero external uploads."
          >
            <span aria-hidden="true">●</span>
            <span>100% Local · Offline</span>
          </div>
        </div>
      </header>

      <main className="main-wrap">
        {activeTab === "configuration" ? (
          <section className="card" role="tabpanel" aria-labelledby="tab-configuration">
            <div className="card-header">
              <div>
                <h1 className="card-title">Configuration</h1>
                <p className="card-subtitle">
                  Control upload limits and ephemeral workspace cleanup rules.
                </p>
              </div>
            </div>

            <form noValidate onSubmit={handleSaveConfig}>
              <div className="config-rows">
                <div className="field">
                  <label htmlFor="max-size-input">
                    Max File Size Limit (<span className="mono">1–2048 MB</span>)
                  </label>
                  <input
                    id="max-size-input"
                    type="number"
                    min={1}
                    max={2048}
                    value={draftConfig.max_file_size_mb}
                    onChange={(e) =>
                      setDraftConfig({
                        ...draftConfig,
                        max_file_size_mb: Number(e.target.value),
                      })
                    }
                  />
                  <div className="preset-row">
                    {[50, 250, 1024, 2048].map((mb) => (
                      <button
                        key={mb}
                        type="button"
                        className="btn-secondary mono"
                        onClick={() => setDraftConfig({ ...draftConfig, max_file_size_mb: mb })}
                      >
                        {mb} MB
                      </button>
                    ))}
                  </div>
                </div>

                <div className="field">
                  <label htmlFor="ttl-input">
                    Ephemeral Workspace TTL (
                    <span className="mono">{draftConfig.temp_ttl_seconds}s</span>)
                  </label>
                  <input
                    id="ttl-input"
                    type="number"
                    min={30}
                    max={86400}
                    value={draftConfig.temp_ttl_seconds}
                    onChange={(e) =>
                      setDraftConfig({
                        ...draftConfig,
                        temp_ttl_seconds: Number(e.target.value),
                      })
                    }
                  />
                </div>

                <div className="switch-row">
                  <div>
                    <div style={{ fontWeight: 600 }}>Purge immediately after download</div>
                    <div style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>
                      Delete uploaded and converted files right after download completes.
                    </div>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={draftConfig.delete_after_download}
                    aria-label="Purge immediately after download"
                    className="switch-btn"
                    onClick={() =>
                      setDraftConfig({
                        ...draftConfig,
                        delete_after_download: !draftConfig.delete_after_download,
                      })
                    }
                  >
                    <span className="switch-thumb" />
                  </button>
                </div>
              </div>

              <button type="submit" className="btn-primary">
                Save Configuration
              </button>

              {configError && (
                <div className="alert alert-error" role="alert">
                  <span>{configError}</span>
                </div>
              )}
              {configSaved && (
                <div className="alert alert-success" role="status">
                  <span>Configuration saved.</span>
                </div>
              )}
            </form>
          </section>
        ) : (
          <section className="card" role="tabpanel" aria-labelledby={`tab-${activeTab}`}>
            <div className="card-header">
              <div>
                <h1 className="card-title" style={{ textTransform: "capitalize" }}>
                  {activeTab} Converter
                </h1>
                <p className="card-subtitle mono">
                  {currentCapability?.formats.map((f) => f.toUpperCase()).join(" · ")}
                </p>
              </div>
              <span className="badge mono">Max {config.max_file_size_mb} MB</span>
            </div>

            {!selectedFile ? (
              <div
                className={`dropzone ${dragOver ? "drag-over" : ""}`}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragOver(true);
                }}
                onDragLeave={() => setDragOver(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragOver(false);
                  handleFileSelection(e.dataTransfer.files?.[0] ?? null);
                }}
              >
                <p className="dropzone-title">Drag & drop a file here</p>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => fileInputRef.current?.click()}
                >
                  Choose File
                </button>
                <input
                  ref={fileInputRef}
                  type="file"
                  hidden
                  data-testid="file-input"
                  onChange={(e) => handleFileSelection(e.target.files?.[0] ?? null)}
                />
                <p className="dropzone-hint">
                  Magic-byte verified locally · Zero internet upload
                </p>
              </div>
            ) : (
              <div>
                <div className="file-bar">
                  <div>
                    <div style={{ fontWeight: 600 }}>{selectedFile.name}</div>
                    <div className="mono" style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
                      {formatBytes(selectedFile.size)}
                    </div>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span className="badge mono">{inferredSource.toUpperCase() || "AUTO"}</span>
                    <button
                      type="button"
                      className="btn-secondary"
                      onClick={() => handleFileSelection(null)}
                    >
                      Change
                    </button>
                  </div>
                </div>

                <div className="controls-grid">
                  <div className="field">
                    <label htmlFor="target-select">Target Format</label>
                    <select
                      id="target-select"
                      value={targetFormat}
                      onChange={(e) => setTargetFormat(e.target.value)}
                    >
                      {validTargets.map((fmt) => (
                        <option key={fmt} value={fmt}>
                          {fmt.toUpperCase()}
                        </option>
                      ))}
                    </select>
                  </div>

                  {activeTab === "images" && (
                    <div className="field">
                      <label htmlFor="quality-select">Quality Preset</label>
                      <select
                        id="quality-select"
                        value={quality}
                        onChange={(e) => setQuality(Number(e.target.value))}
                      >
                        <option value={95}>High (95%)</option>
                        <option value={85}>Balanced (85%)</option>
                        <option value={70}>Compact (70%)</option>
                      </select>
                    </div>
                  )}
                </div>

                <button
                  type="button"
                  className="btn-primary"
                  disabled={isConverting || validTargets.length === 0}
                  aria-busy={isConverting}
                  onClick={() => void handleConvert()}
                >
                  {isConverting ? "Converting locally..." : `Convert to ${targetFormat.toUpperCase()}`}
                </button>
              </div>
            )}

            {errorMsg && (
              <div className="alert alert-error" role="alert">
                <span>{errorMsg}</span>
              </div>
            )}

            {result && (
              <div className="alert alert-success" role="status">
                <div>
                  <strong>Ready:</strong>{" "}
                  <span className="mono">{result.job.output_filename}</span>{" "}
                  {result.job.output_size_bytes !== null && (
                    <span className="mono">({formatBytes(result.job.output_size_bytes)})</span>
                  )}
                </div>
                <button type="button" className="btn-secondary" onClick={() => void handleDownload()}>
                  Download
                </button>
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
