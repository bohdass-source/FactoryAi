"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowLeft, FileText, Gauge, RefreshCw, TriangleAlert, Wrench } from "lucide-react";

type Machine = { id: string; name: string; machine_code: string; type: string; manufacturer: string; model: string; location: string; installation_date: string | null; status: string; description: string | null };
type Failure = { id: string; title: string; description: string; failure_type: string; severity: string; detected_at: string; resolved_at: string | null };
type Ticket = { id: string; title: string; description: string; priority: string; status: string; technician_id: string | null; created_at: string };
type Document = { id: string; filename: string; document_type: string; processing_status: string; chunk_count: number; created_at: string };
type Tab = "failures" | "tickets" | "documents";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const tabs: { id: Tab; label: string }[] = [{ id: "failures", label: "Failures" }, { id: "tickets", label: "Tickets" }, { id: "documents", label: "Documents" }];

function pretty(value: string) { return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase()); }
function date(value: string | null) { return value ? new Date(value).toLocaleDateString() : "Open"; }

export default function MachineDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const [machine, setMachine] = useState<Machine | null>(null);
  const [failures, setFailures] = useState<Failure[]>([]);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [tab, setTab] = useState<Tab>("failures");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [machineResponse, failuresResponse, ticketsResponse, documentsResponse] = await Promise.all([
        fetch(`${apiUrl}/machines/${id}`, { credentials: "include" }),
        fetch(`${apiUrl}/machines/${id}/failures`, { credentials: "include" }),
        fetch(`${apiUrl}/machines/${id}/tickets`, { credentials: "include" }),
        fetch(`${apiUrl}/documents?machine_id=${encodeURIComponent(id)}`, { credentials: "include" }),
      ]);
      if (machineResponse.status === 401 || failuresResponse.status === 401) { window.location.href = "/login"; return; }
      if (machineResponse.status === 404) { setError("Machine not found."); return; }
      if (!machineResponse.ok) throw new Error("Machine could not be loaded.");
      setMachine(await machineResponse.json());
      setFailures(failuresResponse.ok ? await failuresResponse.json() : []);
      setTickets(ticketsResponse.ok ? await ticketsResponse.json() : []);
      setDocuments(documentsResponse.ok ? await documentsResponse.json() : []);
    } catch (loadError) { setError(loadError instanceof Error ? loadError.message : "Machine could not be loaded."); }
    finally { setLoading(false); }
  }

  useEffect(() => { void load(); }, [id]);

  if (loading) return <main className="content"><Link className="back-link" href="/machines"><ArrowLeft size={15} /> Back to machines</Link><section className="detail-loading" aria-busy="true"><Gauge size={22} className="status-spinner" /> Loading machine profile...</section></main>;
  if (error || !machine) return <main className="content"><Link className="back-link" href="/machines"><ArrowLeft size={15} /> Back to machines</Link><section className="detail-empty"><TriangleAlert size={24} /><h2>{error || "Machine not found."}</h2><p>Check the machine link or return to the asset register.</p><button className="primary-button" onClick={() => void load()}><RefreshCw size={15} /> Retry</button></section></main>;

  return <main className="content machine-detail"><Link className="back-link" href="/machines"><ArrowLeft size={15} /> Back to machines</Link><header className="detail-header"><div><p className="eyebrow">ASSET PROFILE / {machine.machine_code}</p><h1>{machine.name}</h1><p className="detail-subtitle">{machine.machine_code} · {pretty(machine.type)} · {machine.location}</p></div><span className={`detail-status ${machine.status}`}>{pretty(machine.status)}</span></header><section className="detail-metadata"><div><span>Manufacturer</span><strong>{machine.manufacturer}</strong></div><div><span>Model</span><strong>{machine.model}</strong></div><div><span>Location</span><strong>{machine.location}</strong></div><div><span>Installed</span><strong>{machine.installation_date ? date(machine.installation_date) : "Not recorded"}</strong></div></section><nav className="detail-tabs" aria-label="Machine details"><div role="tablist">{tabs.map((item) => <button key={item.id} role="tab" aria-selected={tab === item.id} className={tab === item.id ? "active" : ""} onClick={() => setTab(item.id)}>{item.label}<span>{item.id === "failures" ? failures.length : item.id === "tickets" ? tickets.length : documents.length}</span></button>)}</div></nav><section className="detail-panel">{tab === "failures" && <FailureTab failures={failures} />}{tab === "tickets" && <TicketTab tickets={tickets} />}{tab === "documents" && <DocumentTab documents={documents} />}</section></main>;
}

function FailureTab({ failures }: { failures: Failure[] }) { return failures.length === 0 ? <EmptyTab icon={<TriangleAlert size={24} />} title="No failures recorded" text="This machine has no failure records in the current data set." /> : <div className="detail-table-wrap"><table className="detail-table"><thead><tr><th>Detected</th><th>Failure</th><th>Type</th><th>Severity</th><th>State</th></tr></thead><tbody>{failures.map((failure) => <tr key={failure.id}><td>{date(failure.detected_at)}</td><td><strong>{failure.title}</strong><small>{failure.description}</small></td><td>{pretty(failure.failure_type)}</td><td><span className={`detail-badge ${failure.severity}`}>{pretty(failure.severity)}</span></td><td>{failure.resolved_at ? "Resolved" : "Open"}</td></tr>)}</tbody></table></div>; }
function TicketTab({ tickets }: { tickets: Ticket[] }) { return tickets.length === 0 ? <EmptyTab icon={<Wrench size={24} />} title="No tickets linked" text="There are no maintenance tickets for this machine." /> : <div className="detail-table-wrap"><table className="detail-table"><thead><tr><th>Created</th><th>Ticket</th><th>Priority</th><th>Status</th><th>Technician</th></tr></thead><tbody>{tickets.map((ticket) => <tr key={ticket.id}><td>{date(ticket.created_at)}</td><td><strong>{ticket.title}</strong><small>{ticket.description}</small></td><td><span className={`detail-badge ${ticket.priority}`}>{pretty(ticket.priority)}</span></td><td>{pretty(ticket.status)}</td><td>{ticket.technician_id ? "Assigned" : "Unassigned"}</td></tr>)}</tbody></table></div>; }
function DocumentTab({ documents }: { documents: Document[] }) { return documents.length === 0 ? <EmptyTab icon={<FileText size={24} />} title="No documents linked" text="Upload a manual and associate it with this machine to see it here." /> : <div className="detail-table-wrap"><table className="detail-table"><thead><tr><th>Document</th><th>Type</th><th>Status</th><th>Chunks</th><th>Uploaded</th></tr></thead><tbody>{documents.map((document) => <tr key={document.id}><td><strong>{document.filename}</strong></td><td>{pretty(document.document_type)}</td><td><span className={`detail-badge ${document.processing_status}`}>{pretty(document.processing_status)}</span></td><td>{document.chunk_count}</td><td>{date(document.created_at)}</td></tr>)}</tbody></table></div>; }
function EmptyTab({ icon, title, text }: { icon: React.ReactNode; title: string; text: string }) { return <div className="detail-empty compact">{icon}<strong>{title}</strong><p>{text}</p></div>; }
