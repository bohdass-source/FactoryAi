import { LoaderCircle } from "lucide-react";

type Props = { status: string };

export function DocumentStatusBadge({ status }: Props) {
  const normalized = status.toLowerCase();
  const label = normalized.toUpperCase();
  return <span className={`document-status ${normalized}`}>{normalized === "processing" || normalized === "uploaded" ? <LoaderCircle className="status-spinner" size={12} /> : null}{label}</span>;
}
