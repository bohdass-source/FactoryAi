import { FormEvent, KeyboardEvent } from "react";
import { Send } from "lucide-react";

type Props = { value: string; busy: boolean; onChange: (value: string) => void; onSubmit: () => void };

export function ChatComposer({ value, busy, onChange, onSubmit }: Props) {
  function submit(event: FormEvent) { event.preventDefault(); if (!busy && value.trim()) onSubmit(); }
  function keyDown(event: KeyboardEvent<HTMLTextAreaElement>) { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); if (!busy && value.trim()) onSubmit(); } }
  return <form className="chat-composer" onSubmit={submit}><label className="sr-only" htmlFor="assistant-question">Ask the maintenance assistant</label><textarea id="assistant-question" value={value} onChange={(event) => onChange(event.target.value)} onKeyDown={keyDown} maxLength={4000} placeholder="Ask about the plant..." disabled={busy} /><button className="primary-button" type="submit" disabled={busy || !value.trim()} aria-label="Send question"><Send size={16} /></button></form>;
}
