"use client";

import { useParams } from "next/navigation";
import { DragEvent, useEffect, useState } from "react";
import { AppShell, ProjectNav } from "@/components/AppShell";
import { PageHeader } from "@/components/PageHeader";
import { api } from "@/lib/api";

export default function UploadPage() {
  const { id } = useParams<{ id: string }>();
  const [files, setFiles] = useState<any[]>([]);
  const [progress, setProgress] = useState("");
  const [error, setError] = useState("");
  const [preview, setPreview] = useState<any>(null);

  async function load() {
    setFiles(await api(`/api/projects/${id}/files`));
  }
  useEffect(() => { load().catch(() => undefined); }, [id]);

  async function upload(list: FileList | File[]) {
    setError("");
    setProgress("Uploading...");
    const form = new FormData();
    Array.from(list).forEach((file) => form.append("files", file));
    try {
      await api(`/api/projects/${id}/files`, { method: "POST", body: form });
      setProgress("Upload complete");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
      setProgress("");
    }
  }

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    if (event.dataTransfer.files.length) upload(event.dataTransfer.files);
  }

  return (
    <AppShell>
      <ProjectNav projectId={id} />
      <PageHeader
        kicker="Resources"
        title="Document upload"
        description="The static demo lists the seeded CareBridge files. New uploads need the FastAPI backend."
      />
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={onDrop}
        className="card border-dashed p-8 text-center"
      >
        <p className="text-sm text-[var(--muted)]">Drag and drop PDF, DOCX, CSV, XLSX, JSON, or TXT files.</p>
        <input className="mt-4" type="file" multiple onChange={(e) => e.target.files && upload(e.target.files)} />
        {progress && <p className="mt-3 text-sm text-[var(--pine)]">{progress}</p>}
        {error && <p className="mt-3 text-sm text-rose-700">{error}</p>}
      </div>
      <div className="table-wrap mt-5">
        <table className="w-full text-left text-sm">
          <thead>
            <tr><th>File</th><th>Kind</th><th>Status</th><th>Size</th></tr>
          </thead>
          <tbody>
            {files.map((file) => (
              <tr key={file.id}>
                <td>
                  <button className="font-semibold text-[var(--pine)]" onClick={() => setPreview(file)}>{file.original_filename}</button>
                </td>
                <td>{file.classification}</td>
                <td>{file.processing_status}</td>
                <td>{file.size_bytes} bytes</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {preview && (
        <div className="card mt-4 p-5">
          <h2 className="font-semibold">{preview.original_filename}</h2>
          <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap text-xs leading-6 text-[var(--muted)]">{preview.extracted_preview || "No text preview available."}</pre>
        </div>
      )}
    </AppShell>
  );
}
