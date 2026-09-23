export const documentTypes = [
  "machine_manual",
  "maintenance_manual",
  "troubleshooting_guide",
  "safety_manual",
  "service_report",
  "tech_spec",
] as const;

export type DocumentType = (typeof documentTypes)[number];
