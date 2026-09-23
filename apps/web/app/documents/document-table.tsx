import { FileText, Trash2 } from "lucide-react";

import { DocumentStatusBadge } from "./document-status-badge";

export type DocumentItem = {
  id: string;
  filename: string;
  document_type: string;
  machine_id: string | null;
  processing_status: string;
  chunk_count: number;
  file_size: number;
  created_at: string;
};

type Machine = { id: string; machine_code: string; name: string };

type Props = {
  documents: DocumentItem[];
  machines: Machine[];
  loading: boolean;
  deletingId: string;
  onDelete: (document: DocumentItem) => void;
};

export function DocumentTable({ documents, machines, loading, deletingId, onDelete }: Props) {
  const machineById = new Map(machines.map((machine) => [machine.id, machine]));
  if (loading) return <section className="queue document-table-state"><div className="stat"><LoaderText /> <strong>Loading documents...</strong></div></section>;
  if (documents.length === 0) return <section className="queue document-table-state"><FileText size={24} /><strong>No documents match these filters</strong><p>Upload a PDF manual or widen the filters.</p></section>;
  return <section className="queue document-table"><div className="document-row document-header"><span>File</span><span>Type</span><span>Machine</span><span>Status</span><span>Uploaded</span><span>Chunks</span><span>Actions</span></div>{documents.map((document) => { const machine = document.machine_id ? machineById.get(document.machine_id) : undefined; return <div className="document-row" key={document.id}><div className="document-file"><FileText size={17} /><strong>{document.filename}</strong></div><span className="document-muted">{document.document_type}</span><span className="document-muted">{machine ? `${machine.machine_code} / ${machine.name}` : "Unassigned"}</span><DocumentStatusBadge status={document.processing_status} /><span className="document-muted">{new Date(document.created_at).toLocaleString()}</span><span className="document-muted">{document.chunk_count}</span><button className="inspect" onClick={() => onDelete(document)} disabled={deletingId === document.id} title={`Delete ${document.filename}`} aria-label={`Delete ${document.filename}`}><Trash2 size={14} /></button></div>; })}</section>;
}

function LoaderText() {
  return <span className="status-spinner-wrap" aria-hidden="true">...</span>;
}
