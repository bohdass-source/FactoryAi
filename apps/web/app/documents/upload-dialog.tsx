"use client";

import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import { Upload, X } from "lucide-react";

import { documentTypes, DocumentType } from "./document-types";

type Machine = { id: string; machine_code: string; name: string };
type Props = { open: boolean; busy: boolean; machines: Machine[]; onClose: () => void; onSubmit: (file: File, documentType: DocumentType, machineId: string) => Promise<void> };

export function UploadDialog({ open, busy, machines, onClose, onSubmit }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [documentType, setDocumentType] = useState<DocumentType>("maintenance_manual");
  const [machineId, setMachineId] = useState("");
  const [error, setError] = useState("");
  useEffect(() => { if (!open) { setFile(null); setMachineId(""); setError(""); } }, [open]);
  if (!open) return null;

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    const nextFile = event.target.files?.[0] ?? null;
    setError("");
    if (!nextFile) return;
    if (!nextFile.name.toLowerCase().endsWith(".pdf") || (nextFile.type && nextFile.type !== "application/pdf")) { setFile(null); setError("Only PDF files are accepted."); return; }
    if (nextFile.size > 25 * 1024 * 1024) { setFile(null); setError("The PDF must be 25 MB or smaller."); return; }
    setFile(nextFile);
  }

  async function submit(event: FormEvent) { event.preventDefault(); if (!file) { setError("Choose a PDF before uploading."); return; } await onSubmit(file, documentType, machineId); }

  return <div className="dialog-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !busy) onClose(); }}><form className="dialog" role="dialog" aria-modal="true" aria-labelledby="upload-title" onSubmit={submit}><div className="dialog-header"><div><p className="eyebrow">KNOWLEDGE BASE</p><h3 id="upload-title">Upload document</h3></div><button type="button" className="icon-button" onClick={onClose} disabled={busy} aria-label="Close upload dialog"><X size={17} /></button></div><label className="dropzone"><Upload size={22} /><strong>{file ? file.name : "Choose a PDF manual"}</strong><small>PDF only, maximum 25 MB</small><input type="file" accept="application/pdf,.pdf" onChange={chooseFile} /></label><label className="field-label">Document type<select value={documentType} onChange={(event) => setDocumentType(event.target.value as DocumentType)}>{documentTypes.map((type) => <option key={type} value={type}>{type.replaceAll("_", " ")}</option>)}</select></label><label className="field-label">Machine association <select value={machineId} onChange={(event) => setMachineId(event.target.value)}><option value="">Unassigned</option>{machines.map((machine) => <option key={machine.id} value={machine.id}>{machine.machine_code} / {machine.name}</option>)}</select></label>{error && <p className="error-text" role="alert">{error}</p>}<div className="dialog-actions"><button type="button" className="inspect" onClick={onClose} disabled={busy}>Cancel</button><button type="submit" className="primary-button" disabled={busy}>{busy ? "Uploading..." : "Upload PDF"}</button></div></form></div>;
}
