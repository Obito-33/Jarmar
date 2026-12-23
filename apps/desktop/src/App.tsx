import { useEffect, useMemo, useState } from "react";
import {
  Activity, Bot, Code2, FolderKanban, Github, Laptop, MessageSquare,
  PanelLeftClose, Plus, Send, Settings2, ShieldCheck, Smartphone, Sparkles,
  TerminalSquare, Workflow, Zap,
} from "lucide-react";

const API = import.meta.env.VITE_MODX_API_URL || "http://127.0.0.1:8765";

type Health = { status: string; app: string; version: string };
type ModelStatus = {
  provider?: string; model?: string | null; configured?: boolean;
  base_url?: string | null; timeout_seconds?: number; note?: string;
};
type Message = { role: "user" | "assistant"; content: string };

const nav = [
  { label: "Workspace", icon: FolderKanban },
  { label: "AI Chat", icon: MessageSquare },
  { label: "Coding Agent", icon: Code2 },
  { label: "GitHub Agent", icon: Github },
  { label: "PC Control", icon: Laptop },
  { label: "Android Agent", icon: Smartphone },
  { label: "Automations", icon: Workflow },
];

export default function App() {
  const [active, setActive] = useState("AI Chat");
  const [health, setHealth] = useState<Health | null>(null);
  const [model, setModel] = useState<ModelStatus | null>(null);
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: "Welcome to MODX. Your personal AI workspace is ready to connect to a configured model. What would you like to work on?" },
  ]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showSettings, setShowSettings] = useState(false);

  async function refreshStatus() {
    try {
      const [h, m] = await Promise.all([
        fetch(API + "/api/health").then(r => r.ok ? r.json() : Promise.reject()),
        fetch(API + "/api/models").then(r => r.ok ? r.json() : Promise.reject()),
      ]);
      setHealth(h); setModel(m);
    } catch {
      setHealth(null); setModel(null);
    }
  }

  useEffect(() => { void refreshStatus(); const id = window.setInterval(refreshStatus, 12000); return () => window.clearInterval(id); }, []);

  async function sendMessage() {
    const message = draft.trim();
    if (!message || busy) return;
    setMessages(prev => [...prev, { role: "user", content: message }]);
    setDraft(""); setBusy(true); setError("");
    try {
      const response = await fetch(API + "/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "The AI request failed.");
      setMessages(prev => [...prev, { role: "assistant", content: data.reply }]);
    } catch (e) {
      const reason = e instanceof Error ? e.message : "Could not reach MODX backend.";
      setError(reason);
    } finally { setBusy(false); }
  }

  const connectionLabel = health ? "Backend connected" : "Backend offline";
  const statusClass = health ? "online" : "offline";
  const modelLabel = useMemo(() => model?.configured ? (model.model || "Model configured") : "Model not configured", [model]);

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Sparkles size={19}/></div><div><b>MODX</b><small>PERSONAL AI SYSTEM</small></div><button className="icon-btn collapse"><PanelLeftClose size={17}/></button></div>
        <button className="new-chat" onClick={() => { setMessages([{role:"assistant",content:"New MODX conversation. What are we building today?"}]); setActive("AI Chat"); }}><Plus size={16}/> New conversation</button>
        <div className="nav-label">WORKSPACE</div>
        <nav>{nav.map(item => <button key={item.label} className={active === item.label ? "nav-item selected" : "nav-item"} onClick={() => setActive(item.label)}><item.icon size={17}/><span>{item.label}</span>{item.label === "AI Chat" && <i/>}</button>)}</nav>
        <div className="sidebar-bottom">
          <div className="local-card"><ShieldCheck size={16}/><div><b>Local-first mode</b><small>API bound to localhost</small></div></div>
          <button className="nav-item" onClick={() => setShowSettings(v => !v)}><Settings2 size={17}/> Settings</button>
          <div className="profile"><div className="avatar">M</div><div><b>MODX User</b><small>Personal workspace</small></div><span className="dots">•••</span></div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar"><div className="crumb">MODX <span>/</span> {active}</div><div className="top-actions"><div className={"connection " + statusClass}><span/>{connectionLabel}</div><button className="icon-btn" onClick={() => setShowSettings(v => !v)} title="Settings"><Settings2 size={18}/></button></div></header>
        {showSettings && <section className="settings-panel"><b>Connection settings</b><p>Backend URL: <code>{API}</code></p><p>Provider: {model?.provider || "Not available"}</p><p>Model: {modelLabel}</p><p className="muted">Configure credentials in your local .env file. MODX never displays your API key.</p></section>}
        {active === "AI Chat" ? (
          <section className="chat-layout">
            <div className="chat-heading"><div><div className="eyebrow"><span className="pulse"/> YOUR AI WORKSPACE</div><h1>What are we building <em>today?</em></h1><p>One workspace for ideas, code, projects and automation.</p></div><div className="model-chip"><Bot size={15}/><span>{modelLabel}</span></div></div>
            <div className="messages">
              {messages.map((m, i) => <div className={"message " + m.role} key={i}><div className="message-avatar">{m.role === "assistant" ? <Sparkles size={16}/> : "Y"}</div><div className="message-body"><div className="message-name">{m.role === "assistant" ? "MODX Assistant" : "You"}</div><p>{m.content}</p></div></div>)}
              {busy && <div className="message assistant"><div className="message-avatar"><Sparkles size={16}/></div><div className="message-body"><div className="message-name">MODX Assistant</div><p className="typing">Thinking<span>.</span><span>.</span><span>.</span></p></div></div>}
              {error && <div className="error-note"><Activity size={15}/>{error}</div>}
            </div>
            <div className="composer-wrap"><div className="composer"><textarea value={draft} onChange={e => setDraft(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void sendMessage(); } }} placeholder="Ask MODX to help you build something..." rows={2}/><div className="composer-footer"><span><Zap size={13}/> Enter to send · Shift + Enter for new line</span><button className="send-btn" onClick={() => void sendMessage()} disabled={busy || !draft.trim()}><Send size={15}/> Send</button></div></div><div className="privacy-note"><ShieldCheck size={12}/> Your workspace runs locally. Provider requests go only to the endpoint you configure.</div></div>
          </section>
        ) : (
          <section className="module-page"><div className="module-icon"><Sparkles size={24}/></div><div className="eyebrow">COMING IN THE NEXT MILESTONE</div><h1>{active}</h1><p>This module is part of the MODX roadmap. Its foundation will be added after the desktop chat milestone.</p><div className="module-grid"><div><Code2/><b>Planned integration</b><small>Connected to the MODX AI core</small></div><div><ShieldCheck/><b>Permission controls</b><small>Actions require explicit approval</small></div><div><Activity/><b>Live activity</b><small>Progress and execution logs</small></div></div></section>
        )}
      </main>
    </div>
  );
}
