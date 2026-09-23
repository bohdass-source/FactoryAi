import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { Message } from "./assistant-types";
import { SourcesList } from "./sources-list";

export function MessageBubble({ message }: { message: Message }) {
  const isAssistant = message.role === "assistant";
  return <article className={`message-bubble ${isAssistant ? "assistant" : "user"}`}><div className="message-meta"><span>{isAssistant ? "FACTORYAI" : "YOU"}</span>{isAssistant && message.route && <span className={`route-badge ${message.route.toLowerCase()}`}>{message.route}</span>}</div><div className="message-content">{isAssistant ? <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown> : <p>{message.content}</p>}</div>{isAssistant && message.tools_used.length > 0 && <p className="tools-used">Tools used: {message.tools_used.join(", ")}</p>}{isAssistant && <SourcesList sources={message.sources} />}</article>;
}
