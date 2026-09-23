"use client";

import { FormEvent, useState } from "react";
import { Factory, LogIn } from "lucide-react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default function LoginPage() {
  const [email, setEmail] = useState(""); const [password, setPassword] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent) { event.preventDefault(); setBusy(true); setError(""); const response = await fetch(`${apiUrl}/auth/login`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ username: email, password }) }); if (response.ok) window.location.href = "/"; else setError("Incorrect email or password"); setBusy(false); }
  return <main className="auth-page"><form className="auth-card" onSubmit={submit}><div className="brand auth-brand"><span className="brand-mark"><Factory size={18} /></span><span>Factory<span className="accent">AI</span></span></div><p className="eyebrow">NORTHLINE FABRICATION</p><h1>Welcome back</h1><p className="hero-copy">Sign in to inspect the plant.</p><label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label><label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required /></label>{error && <p className="error-text">{error}</p>}<button className="primary-button" disabled={busy}><LogIn size={16} /> {busy ? "Signing in..." : "Sign in"}</button><a href="/register" className="auth-link">Create an account</a></form></main>;
}
