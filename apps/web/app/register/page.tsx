"use client";

import { FormEvent, useState } from "react";
import { Factory, UserPlus } from "lucide-react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export default function RegisterPage() {
  const [name, setName] = useState(""); const [email, setEmail] = useState(""); const [password, setPassword] = useState(""); const [error, setError] = useState("");
  async function submit(event: FormEvent) { event.preventDefault(); setError(""); const response = await fetch(`${apiUrl}/auth/register`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ full_name: name, email, password }) }); if (response.ok) window.location.href = "/login"; else setError((await response.json()).detail ?? "Registration failed"); }
  return <main className="auth-page"><form className="auth-card" onSubmit={submit}><div className="brand auth-brand"><span className="brand-mark"><Factory size={18} /></span><span>Factory<span className="accent">AI</span></span></div><p className="eyebrow">NEW OPERATOR</p><h1>Create account</h1><label>Full name<input value={name} onChange={(event) => setName(event.target.value)} required /></label><label>Email<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required /></label><label>Password<input type="password" minLength={8} value={password} onChange={(event) => setPassword(event.target.value)} required /></label>{error && <p className="error-text">{error}</p>}<button className="primary-button"><UserPlus size={16} /> Create account</button><a href="/login" className="auth-link">Already have an account?</a></form></main>;
}
