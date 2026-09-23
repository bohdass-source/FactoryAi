import { FileText } from "lucide-react";

import { Source } from "./assistant-types";

export function SourcesList({ sources }: { sources: Source[] }) {
  const unique = Array.from(new Map(sources.map((source) => [`${source.document_id ?? source.filename}:${source.page ?? ""}:${source.chunk_index ?? ""}`, source])).values());
  if (!unique.length) return null;
  return <div className="sources-list"><p className="eyebrow">SOURCES</p>{unique.map((source, index) => <div className="source-card" key={`${source.filename}-${source.page}-${index}`}><FileText size={15} /><div><strong>{source.filename}</strong><small>{source.page ? `Page ${source.page}` : "Document source"}{typeof source.score === "number" ? ` / ${(source.score * 100).toFixed(0)}% match` : ""}</small></div></div>)}</div>;
}
