"use client";

import { useCallback, useEffect, useState } from "react";
import { FileText, Filter, RefreshCw, Upload } from "lucide-react";

import { DocumentTable, DocumentItem } from "./document-table";
import { DocumentType, documentTypes } from "./document-types";
import { UploadDialog } from "./upload-dialog";

type Machine = { id: string; machine_code: string; name: string };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

function errorDetail(payload: unknown, fallback: string) { return typeof payload === "object" && payload !== null && "detail" in payload && typeof payload.detail === "string" ? payload.detail : fallback; }

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [machines, setMachines] = useState<Machine[]>([]);
  const [status, setStatus] = useState("");
  const [documentType, setDocumentType] = useState("");
  const [machineId, setMachineId] = useState("");
  const [loading, setLoading] = useState(true);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [deletingId, setDeletingId] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadDocuments = useCallback(async (showLoading = false) => {
    if (showLoading) setLoading(true);
    const params = new URLSearchParams();
    if (status) params.set("processing_status", status);
    if (documentType) params.set("document_type", documentType);
    if (machineId) params.set("machine_id", machineId);
    try {
      const response = await fetch(`${apiUrl}/documents?${params}`, { credentials: "include" });
      if (response.status === 401) { window.location.href = "/login"; return; }
      if (!response.ok) throw new Error("Documents could not be loaded.");
      setDocuments(await response.json()); setError("");
    } catch (loadError) { setError(loadError instanceof Error ? loadError.message : "Documents could not be loaded."); }
    finally { if (showLoading) setLoading(false); }
  }, [documentType, machineId, status]);

  useEffect(() => { void loadDocuments(true); }, [loadDocuments]);
  useEffect(() => { if (!documents.some((item) => item.processing_status === "uploaded" || item.processing_status === "processing")) return; const timer = window.setInterval(() => void loadDocuments(), 5000); return () => window.clearInterval(timer); }, [documents, loadDocuments]);
  useEffect(() => { fetch(`${apiUrl}/machines?size=100`, { credentials: "include" }).then(async (response) => { if (response.ok) setMachines((await response.json()).items); }).catch(() => undefined); }, []);

  async function upload(file: File, type: DocumentType, selectedMachineId: string) {
    setUploading(true); setMessage(""); setError("");
    const form = new FormData(); form.append("file", file); form.append("document_type", type); if (selectedMachineId) form.append("machine_id", selectedMachineId);
    try { const response = await fetch(`${apiUrl}/documents`, { method: "POST", credentials: "include", body: form }); const payload = await response.json().catch(() => null); if (response.status === 401) { window.location.href = "/login"; return; } if (!response.ok) throw new Error(errorDetail(payload, "Upload failed.")); setUploadOpen(false); setMessage("Document uploaded. Processing status will update automatically."); await loadDocuments(); } catch (uploadError) { setError(uploadError instanceof Error ? uploadError.message : "Upload failed."); } finally { setUploading(false); }
  }

  async function remove(document: DocumentItem) { if (!window.confirm(`Delete ${document.filename}?`)) return; setDeletingId(document.id); setMessage(""); setError(""); try { const response = await fetch(`${apiUrl}/documents/${document.id}`, { method: "DELETE", credentials: "include" }); if (response.status === 401) { window.location.href = "/login"; return; } if (!response.ok) throw new Error(response.status === 404 ? "Document not found or access was denied." : "Document could not be deleted."); setMessage("Document deleted."); await loadDocuments(); } catch (deleteError) { setError(deleteError instanceof Error ? deleteError.message : "Document could not be deleted."); } finally { setDeletingId(""); } }

  return <main className="content"><header className="topbar"><div><p className="eyebrow">KNOWLEDGE BASE</p><h1>Documents</h1></div><button className="profile" onClick={() => setUploadOpen(true)} disabled={uploading}><Upload size={15} /> Upload PDF</button></header><div className="hero"><div><p className="eyebrow warm">DOCUMENT PIPELINE</p><h2>Keep the knowledge close.</h2><p className="hero-copy">Upload manuals and service reports. The table follows extraction and chunk processing automatically.</p></div><RefreshCw size={28} /></div><div className="document-toolbar"><Filter size={16} /><label>Status<select value={status} onChange={(event) => setStatus(event.target.value)}><option value="">All statuses</option><option value="uploaded">Uploaded</option><option value="processing">Processing</option><option value="ready">Ready</option><option value="failed">Failed</option></select></label><label>Type<select value={documentType} onChange={(event) => setDocumentType(event.target.value)}><option value="">All types</option>{documentTypes.map((type) => <option key={type} value={type}>{type.replaceAll("_", " ")}</option>)}</select></label><label>Machine<select value={machineId} onChange={(event) => setMachineId(event.target.value)}><option value="">All machines</option>{machines.map((machine) => <option key={machine.id} value={machine.id}>{machine.machine_code} / {machine.name}</option>)}</select></label><button className="icon-button" onClick={() => void loadDocuments(true)} aria-label="Refresh documents"><RefreshCw size={15} /></button></div>{message && <p className="success-text" role="status">{message}</p>}{error && <p className="error-text" role="alert">{error}</p>}<DocumentTable documents={documents} machines={machines} loading={loading} deletingId={deletingId} onDelete={remove} /><UploadDialog open={uploadOpen} busy={uploading} machines={machines} onClose={() => setUploadOpen(false)} onSubmit={upload} /></main>;
}