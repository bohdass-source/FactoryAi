export type Route = "RAG" | "DATABASE" | "HYBRID" | "FALLBACK";
export type Source = { document_id?: string; filename: string; page?: number; chunk_id?: string; chunk_index?: number; score?: number };
export type Message = { id: string; role: "user" | "assistant"; content: string; route: Route | null; tools_used: string[]; sources: Source[]; latency_ms?: number | null; model?: string | null; created_at: string };
export type Conversation = { id: string; title: string; created_at: string; updated_at: string };
