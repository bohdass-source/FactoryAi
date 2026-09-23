import { MessageSquarePlus, Trash2 } from "lucide-react";

import { Conversation } from "./assistant-types";

type Props = { conversations: Conversation[]; activeId: string; loading: boolean; deletingId: string; onCreate: () => void; onSelect: (id: string) => void; onDelete: (conversation: Conversation) => void };

export function ConversationSidebar({ conversations, activeId, loading, deletingId, onCreate, onSelect, onDelete }: Props) {
  return <aside className="assistant-sidebar"><div className="assistant-sidebar-head"><div><p className="eyebrow">WORKSPACE</p><h3>Conversations</h3></div><button className="icon-button" onClick={onCreate} aria-label="Create new conversation"><MessageSquarePlus size={16} /></button></div>{loading ? <p className="sidebar-empty">Loading...</p> : conversations.length === 0 ? <p className="sidebar-empty">No conversations yet.</p> : <nav className="conversation-list">{conversations.map((conversation) => <div className={`conversation-item ${conversation.id === activeId ? "active" : ""}`} key={conversation.id}><button onClick={() => onSelect(conversation.id)}>{conversation.title}</button><button className="conversation-delete" onClick={() => onDelete(conversation)} disabled={deletingId === conversation.id} aria-label={`Delete ${conversation.title}`}><Trash2 size={13} /></button></div>)}</nav>}</aside>;
}
