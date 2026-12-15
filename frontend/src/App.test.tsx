import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

describe("UniversalConverter UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/api/capabilities")) {
          return Promise.resolve(
            new Response(
              JSON.stringify([
                {
                  category: "images",
                  enabled: true,
                  formats: ["png", "heic"],
                  supported_pairs: { png: ["heic"], heic: ["png"] },
                },
                {
                  category: "documents",
                  enabled: true,
                  formats: ["md", "pdf"],
                  supported_pairs: { md: ["pdf"], pdf: ["md"] },
                },
                {
                  category: "audio",
                  enabled: true,
                  formats: ["mp3", "wav"],
                  supported_pairs: { mp3: ["wav"], wav: ["mp3"] },
                },
                {
                  category: "video",
                  enabled: true,
                  formats: ["mp4", "webm"],
                  supported_pairs: { mp4: ["webm"], webm: ["mp4"] },
                },
              ]),
              { status: 200 }
            )
          );
        }
        if (url.endsWith("/api/config")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                max_file_size_mb: 1,
                temp_ttl_seconds: 300,
                delete_after_download: true,
              }),
              { status: 200 }
            )
          );
        }
        return Promise.resolve(new Response("{}", { status: 404 }));
      })
    );
  });

  it("supports keyboard ArrowRight navigation across all 5 tabs", async () => {
    render(<App />);
    const imagesTab = screen.getByRole("tab", { name: "Images" });
    imagesTab.focus();
    fireEvent.keyDown(imagesTab, { key: "ArrowRight" });
    expect(screen.getByRole("tab", { name: "Documents" })).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(screen.getByRole("tab", { name: "Documents" }), { key: "ArrowRight" });
    expect(screen.getByRole("tab", { name: "Audio" })).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(screen.getByRole("tab", { name: "Audio" }), { key: "ArrowRight" });
    expect(screen.getByRole("tab", { name: "Video" })).toHaveAttribute("aria-selected", "true");

    fireEvent.keyDown(screen.getByRole("tab", { name: "Video" }), { key: "ArrowRight" });
    expect(screen.getByRole("tab", { name: "Configuration" })).toHaveAttribute(
      "aria-selected",
      "true"
    );
  });

  it("enforces client-side size limit before upload", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByText("Max 1 MB")).toBeInTheDocument());

    const input = screen.getByTestId("file-input");
    const bigFile = new File([new Uint8Array(1024 * 1024 + 10)], "huge.png", {
      type: "image/png",
    });
    fireEvent.change(input, { target: { files: [bigFile] } });
    expect(screen.getByRole("alert")).toHaveTextContent(/exceeds the configured 1 MB limit/i);
  });

  it("converts a file and downloads with X-Job-Token header", async () => {
    const fetchMock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/api/capabilities")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                category: "images",
                enabled: true,
                formats: ["png", "heic"],
                supported_pairs: { png: ["heic"], heic: ["png"] },
              },
            ]),
            { status: 200 }
          )
        );
      }
      if (url.endsWith("/api/config")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              max_file_size_mb: 100,
              temp_ttl_seconds: 300,
              delete_after_download: true,
            }),
            { status: 200 }
          )
        );
      }
      if (url.endsWith("/api/convert")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              job_id: "job-123",
              category: "images",
              source_format: "png",
              target_format: "heic",
              file_size_bytes: 4,
              output_filename: "pic.heic",
              output_size_bytes: 8,
              status: "completed",
              error_message: null,
              created_at: "2026-12-14T00:00:00Z",
              expires_at: "2026-12-14T00:05:00Z",
            }),
            { status: 200, headers: { "X-Job-Token": "secret-token-xyz" } }
          )
        );
      }
      if (url.endsWith("/api/jobs/job-123/download")) {
        expect((init?.headers as Record<string, string>)["X-Job-Token"]).toBe("secret-token-xyz");
        return Promise.resolve(new Response(new Uint8Array([1, 2, 3]), { status: 200 }));
      }
      return Promise.resolve(new Response("{}", { status: 404 }));
    });
    vi.stubGlobal("fetch", fetchMock);
    vi.stubGlobal("URL", {
      ...URL,
      createObjectURL: vi.fn(() => "blob:mock"),
      revokeObjectURL: vi.fn(),
    });

    render(<App />);
    const input = screen.getByTestId("file-input");
    fireEvent.change(input, {
      target: { files: [new File([new Uint8Array([1, 2, 3, 4])], "pic.png", { type: "image/png" })] },
    });

    fireEvent.click(screen.getByRole("button", { name: /Convert to HEIC/i }));
    await waitFor(() => expect(screen.getByRole("button", { name: "Download" })).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "Download" }));
    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/jobs/job-123/download",
        expect.objectContaining({ headers: { "X-Job-Token": "secret-token-xyz" } })
      )
    );
  });

  it("validates and saves Configuration updates", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("tab", { name: "Configuration" }));
    const maxInput = screen.getByLabelText(/Max File Size Limit/i);
    fireEvent.change(maxInput, { target: { value: "5000" } });
    fireEvent.click(screen.getByRole("button", { name: "Save Configuration" }));
    expect(screen.getByRole("alert")).toHaveTextContent(/between 1 and 2048 MB/i);
  });
});
