"use client";

import { Activity, ArrowUpRight, Bot, Cog, LoaderCircle, Wrench } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

type DashboardData = { kpis: { total_machines: number; active_machines: number; offline_machines: number; open_tickets: number; critical_tickets: number } };
const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default function Home() {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { void (async () => { try { const response = await fetch(`${apiUrl}/analytics/dashboard`, { credentials: "include" }); if (response.status === 401) { window.location.href = "/login"; return; } if (!response.ok) throw new Error(); setDashboard(await response.json()); } catch { setError("Live dashboard metrics are unavailable."); } })(); }, []);
  const kpis = dashboard?.kpis;
  const availability = kpis?.total_machines ? ((kpis.active_machines / kpis.total_machines) * 100).toFixed(1) : "--";
  const stats = kpis ? [["Machines online", `${kpis.active_machines} / ${kpis.total_machines}`, `${availability}% active`, "good"], ["Open tickets", String(kpis.open_tickets), `${kpis.critical_tickets} critical`, "alert"], ["Machines offline", String(kpis.offline_machines), "requires review", "alert"]] : [];
  return (
    <main className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark"><Cog size={18} /></span><span>Factory<span className="accent">AI</span></span></div>
        <nav><Link className="active" href="/"><Activity size={16} /> Overview</Link><Link href="/machines"><Cog size={16} /> Machines</Link><Link href="/maintenance"><Wrench size={16} /> Maintenance</Link><Link href="/assistant"><Bot size={16} /> Assistant</Link><Link href="/analytics"><Activity size={16} /> Analytics</Link><Link href="/documents"><Bot size={16} /> Documents</Link></nav>
        <div className="sidebar-foot"><span className="status-dot" /> Demo plant online</div>
      </aside>
      <section className="content" id="overview">
        <header className="topbar"><div><p className="eyebrow">NORTHLINE FABRICATION / SHIFT 02</p><h1>Operations overview</h1></div><button className="profile">AS <span>Alexey Smirnov</span></button></header>
        <div className="hero"><div><p className="eyebrow warm">LIVE OPERATIONS</p><h2>Keep the line moving.</h2><p className="hero-copy">A clear view of machine health, active work, and the signals worth acting on today.</p></div><div className="hero-signal"><span className="signal-line" /><strong>{availability === "--" ? <LoaderCircle className="status-spinner" size={30} /> : `${availability}%`}</strong><small>active machines</small></div></div>
        {error ? <p className="error-text" role="alert">{error}</p> : <div className="stat-grid" aria-busy={!kpis}>{kpis ? stats.map(([label, value, note, tone]) => <article className="stat" key={label}><p>{label}</p><strong>{value}</strong><span className={tone}>{note}</span></article>) : Array.from({ length: 3 }, (_, index) => <article className="stat" key={index}><p>Loading metric...</p><strong className="skeleton-number">...</strong></article>)}</div>}
        <div className="section-head"><div><p className="eyebrow">LIVE QUEUE</p><h3>Needs attention</h3></div><a href="#all">View all <ArrowUpRight size={15} /></a></div>
        <div className="queue"><div className="queue-row"><span className="priority critical">CRITICAL</span><div><strong>Motor overheating</strong><small>M-102 / Press line 2</small></div><span className="queue-time">Opened 18 min ago</span><button className="inspect">Inspect</button></div><div className="queue-row"><span className="priority high">HIGH</span><div><strong>Bearing vibration above limit</strong><small>M-118 / Assembly hall</small></div><span className="queue-time">Opened 2h ago</span><button className="inspect">Inspect</button></div></div>
      </section>
    </main>
  );
}
