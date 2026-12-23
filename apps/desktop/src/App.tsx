import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, Bot, Code2, FolderKanban, Github, Laptop, MessageSquare,
  PanelLeftClose, Plus, Send, Settings2, ShieldCheck, Smartphone, Sparkles,
  Workflow, Save, Folder, FileCode2, RefreshCw, ChevronRight, AlertCircle,
} from "lucide-react";

const API = import.meta.env.VITE_JARMAR_API_URL || "http://127.0.0.1:8765";
type Health = { status: string; app: string; version: string };
type ModelStatus = { configured?: boolean; default_model_id?: string; providers?: {id:string;name:string;model:string;base_url:string}[]; note?: string };
type Message = { role: "user" | "assistant"; content: string };
type Workspace = { id: string; name: string; path: string };
type Entry = { name: string; path: string; kind: "file" | "directory" };
type Listing = { workspace: Workspace; path: string; entries: Entry[] };

const nav = [
  { label: "Workspace", icon: FolderKanban },
  { label: "AI Chat", icon: MessageSquare },
  { label: "Coding Agent", icon: Code2 },
  { label: "Languages", icon: Code2 },
  { label: "GitHub Agent", icon: Github },
  { label: "PC Control", icon: Laptop },
  { label: "Android Agent", icon: Smartphone },
  { label: "Automations", icon: Workflow },
];

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(API + path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "JARMAR API request failed.");
  return data as T;
}

function GitHubInspector() {
  const [repository,setRepository]=useState("Obito-33/Jarmar");
  const [branches,setBranches]=useState<{name:string;commit_sha:string;protected:boolean}[]>([]);
  const [defaultBranch,setDefaultBranch]=useState("");
  const [selectedBranch,setSelectedBranch]=useState("");
  const [result,setResult]=useState<{full_name:string;description:string|null;default_branch:string;selected_branch:string;language:string|null;stars:number;file_count:number;top_level:string[];readme_excerpt:string;url:string}|null>(null);
  const [busy,setBusy]=useState(false); const [branchBusy,setBranchBusy]=useState(false); const [error,setError]=useState("");
  async function loadBranches(){
    setBranchBusy(true);setError("");setResult(null);
    try{
      const data=await api<{default_branch:string;branches:{name:string;commit_sha:string;protected:boolean}[]}>("/api/github/branches?repository="+encodeURIComponent(repository));
      setBranches(data.branches);setDefaultBranch(data.default_branch);
      setSelectedBranch(data.default_branch||data.branches[0]?.name||"");
    }catch(e){setError(e instanceof Error?e.message:"Could not load branches.");}
    finally{setBranchBusy(false);}
  }
  async function inspect(){
    setBusy(true);setError("");
    try{
      const data=await api<typeof result>("/api/github/analyze",{method:"POST",body:JSON.stringify({repository,branch:selectedBranch||undefined})});
      setResult(data);
    }catch(e){setError(e instanceof Error?e.message:"GitHub analysis failed.");}
    finally{setBusy(false);}
  }
  return <section className="coding-layout"><div className="coding-heading"><div><div className="eyebrow">READ-ONLY REPOSITORY INSPECTION</div><h1>Understand your <em>repository.</em></h1><p>Inspect public GitHub repository metadata, branches, structure and README without cloning it.</p></div><span className="secure-pill"><ShieldCheck size={14}/> Read-only</span></div>
  <div className="project-register"><input value={repository} onChange={e=>{setRepository(e.target.value);setBranches([]);setResult(null);setSelectedBranch("");}} placeholder="owner/repository or GitHub URL"/><button onClick={()=>void loadBranches()} disabled={branchBusy||!repository.trim()}><Github size={15}/>{branchBusy?"Loading...":"Load branches"}</button></div>
  {branches.length>0&&<div className="project-register"><select value={selectedBranch} onChange={e=>{setSelectedBranch(e.target.value);setResult(null);}} aria-label="Select GitHub branch">{branches.map(item=><option key={item.name} value={item.name}>{item.name}{item.name===defaultBranch?" · default":""}{item.protected?" · protected":""}</option>)}</select><button onClick={()=>void inspect()} disabled={busy||!selectedBranch}><Github size={15}/>{busy?"Analyzing...":"Analyze selected branch"}</button></div>}
  {error&&<div className="workspace-notice"><AlertCircle size={14}/>{error}</div>}
  {result&&<div className="repo-result"><div className="repo-title"><div><h2>{result.full_name}</h2><p>{result.description||"No description provided."}</p></div><a href={result.url} target="_blank" rel="noreferrer">Open on GitHub ↗</a></div>
  <div className="repo-stats"><div><b>{result.language||"Unknown"}</b><small>Primary language</small></div><div><b>{result.selected_branch}</b><small>Analyzed branch</small></div><div><b>{result.file_count.toLocaleString()}</b><small>Tree entries</small></div><div><b>{result.stars.toLocaleString()}</b><small>Stars</small></div></div>
  <h3>Top-level structure</h3><div className="repo-folders">{result.top_level.map(name=><span key={name}><Folder size={14}/>{name}</span>)}</div>
  <h3>README preview</h3><pre className="readme-preview">{result.readme_excerpt||"No README file found."}</pre></div>}
  <p className="workspace-footnote"><ShieldCheck size={13}/> Public repositories only in this version. Branch inspection is read-only; it does not push commits, modify files or access private repositories.</p></section>;
}

function CodingWorkspace({ selectedModel }: { selectedModel: string }) {
  const [projects, setProjects] = useState<Workspace[]>([]);
  const [selected, setSelected] = useState("");
  const [folderPath, setFolderPath] = useState("");
  const [listing, setListing] = useState<Listing | null>(null);
  const [filePath, setFilePath] = useState("");
  const [content, setContent] = useState("");
  const [originalContent, setOriginalContent] = useState("");
  const [showDiff, setShowDiff] = useState(false);
  const [backups, setBackups] = useState<{id:string;created_at:string}[]>([]);
  const [showBackups, setShowBackups] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [agentTask, setAgentTask] = useState("");
  const [agentBusy, setAgentBusy] = useState(false);
  const [activeRunId, setActiveRunId] = useState("");
  const [agentResult, setAgentResult] = useState("");
  const [validationResult, setValidationResult] = useState("");
  const [validationBusy, setValidationBusy] = useState(false);
  const [analysisBusy, setAnalysisBusy] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<{status:string;files_checked:number;warnings:number;errors:number;fix_preview_count:number;automatic_fixes_applied:number;unsupported_languages:string[];diagnostics_truncated:boolean;execution_performed:boolean;diagnostics:{path:string;line:number;column?:number;severity:string;code:string;message:string;fix_suggestion?:string;preview?:{before:string;after:string}}[]} | null>(null);
  const [agentHistory, setAgentHistory] = useState<{id:string;task:string;status:string;final:string;created_at:string;steps:{tool:string;status:string}[]}[]>([]);

  async function loadAgentHistory() {
    try { setAgentHistory(await api("/api/agent/history?limit=20")); } catch { /* backend may still be starting */ }
  }
  async function loadProjects() {
    const rows = await api<Workspace[]>("/api/workspaces");
    setProjects(rows);
    if (!selected && rows.length) setSelected(rows[0].id);
  }
  async function browse(id: string, path = "") {
    setBusy(true); setNotice("");
    try {
      const data = await api<Listing>(`/api/workspaces/${id}/files?path=${encodeURIComponent(path)}`);
      setListing(data); setSelected(id); setFilePath(""); setContent(""); setOriginalContent(""); setDirty(false); setBackups([]); setShowBackups(false); setShowDiff(false);
    } catch (e) { setNotice(e instanceof Error ? e.message : "Could not browse folder."); }
    finally { setBusy(false); }
  }
  async function openFile(path: string) {
    if (!selected) return;
    setBusy(true); setNotice("");
    try {
      const data = await api<{content:string}>(`/api/workspaces/${selected}/file?path=${encodeURIComponent(path)}`);
      setFilePath(path); setContent(data.content); setOriginalContent(data.content); setDirty(false); setShowDiff(false); setShowBackups(false); setBackups([]);
    } catch (e) { setNotice(e instanceof Error ? e.message : "Could not open file."); }
    finally { setBusy(false); }
  }
  async function registerFolder() {
    if (!folderPath.trim()) return;
    setBusy(true); setNotice("");
    try {
      const project = await api<Workspace>("/api/workspaces", {
        method: "POST", body: JSON.stringify({ path: folderPath.trim() }),
      });
      const rows = await api<Workspace[]>("/api/workspaces");
      setProjects(rows); setFolderPath(""); await browse(project.id);
      setNotice("Project folder registered.");
    } catch (e) { setNotice(e instanceof Error ? e.message : "Could not register folder."); }
    finally { setBusy(false); }
  }
  async function runOneShot() {
    if (!selected || !agentTask.trim() || agentBusy) return;
    const runId = window.crypto.randomUUID();
    setActiveRunId(runId); setAgentBusy(true); setAgentResult(""); setNotice("");
    try {
      const result = await api<{status:string;final:string;run_id?:string;plan?:string[];summary?:string[];steps?:{step:string;tool:string;status:string}[]}>("/api/agent/run", {
        method: "POST", body: JSON.stringify({ workspace_id: selected, task: agentTask.trim(), provider_id: selectedModel || undefined, run_id: runId, timeout_seconds: 180 })
      });
      const planLines = result.plan?.map((item, index) => String(index + 1) + ". " + item) || [];
      setAgentResult(["Status: " + result.status.toUpperCase(), result.final, ...(planLines.length ? ["Plan:", ...planLines] : []), ...(result.summary || []), "Steps completed: " + (result.steps?.length || 0)].join("\n"));
      await loadAgentHistory();
      if (listing) await browse(selected, listing.path);
    } catch (e) { setAgentResult(e instanceof Error ? e.message : "Agent task failed."); }
    finally { setAgentBusy(false); setActiveRunId(""); }
  }

  async function stopOneShot() {
    if (!activeRunId) return;
    try {
      await api("/api/agent/cancel/" + activeRunId, { method: "POST" });
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Could not stop the agent run.");
    }
  }
  async function runValidation() {
    if (!selected || validationBusy) return;
    setValidationBusy(true); setValidationResult("");
    try {
      const result = await api<{status:string;files_checked:number;checked:string[];errors:{path:string;error:string}[];execution_performed:boolean}>(`/api/workspaces/${selected}/validate`);
      setValidationResult([
        `Static validation: ${result.status.toUpperCase()}`,
        `Files checked: ${result.files_checked}`,
        `Project code executed: ${result.execution_performed ? "yes" : "no"}`,
        ...result.errors.map(item => `ERROR ${item.path}: ${item.error}`),
      ].join("\n"));
    } catch (e) { setValidationResult(e instanceof Error ? e.message : "Validation failed."); }
    finally { setValidationBusy(false); }
  }

  async function runStaticAnalysis() {
    if (!selected || analysisBusy) return;
    setAnalysisBusy(true); setAnalysisResult(null);
    try {
      const result = await api<NonNullable<typeof analysisResult>>(`/api/workspaces/${selected}/analyze`);
      setAnalysisResult(result);
    } catch (e) {
      setAnalysisResult({status:"request_failed",files_checked:0,warnings:0,errors:1,fix_preview_count:0,automatic_fixes_applied:0,unsupported_languages:[],diagnostics_truncated:false,execution_performed:false,diagnostics:[{path:"",line:0,severity:"error",code:"ANALYSIS-REQUEST",message:e instanceof Error ? e.message : "Static analysis failed."}]});
    } finally { setAnalysisBusy(false); }
  }

  async function loadBackups() {
    if (!selected || !filePath) return;
    try {
      const rows = await api<{id:string;created_at:string}[]>(`/api/workspaces/${selected}/backups?path=${encodeURIComponent(filePath)}`);
      setBackups(rows); setShowBackups(true);
    } catch (e) { setNotice(e instanceof Error ? e.message : "Could not load backups."); }
  }
  async function restoreBackup(backupId: string) {
    if (!selected || !filePath) return;
    if (!window.confirm(`Restore ${filePath} from this backup? The current file will first be backed up.`)) return;
    setBusy(true); setNotice("");
    try {
      await api(`/api/workspaces/${selected}/restore?path=${encodeURIComponent(filePath)}`, {method:"POST",body:JSON.stringify({backup_id:backupId})});
      const data = await api<{content:string}>(`/api/workspaces/${selected}/file?path=${encodeURIComponent(filePath)}`);
      setContent(data.content); setOriginalContent(data.content); setDirty(false);
      const rows = await api<{id:string;created_at:string}[]>(`/api/workspaces/${selected}/backups?path=${encodeURIComponent(filePath)}`);
      setBackups(rows); setShowBackups(true);
      setNotice("Backup restored. The previous version was preserved as a new backup.");
    } catch (e) { setNotice(e instanceof Error ? e.message : "Restore failed."); }
    finally { setBusy(false); }
  }

  async function saveFile() {
    if (!selected || !filePath) return;
    setBusy(true); setNotice("");
    try {
      await api(`/api/workspaces/${selected}/file?path=${encodeURIComponent(filePath)}`,
        { method: "PUT", body: JSON.stringify({ content }) });
      setDirty(false); setOriginalContent(content); setShowDiff(false); setNotice("File saved successfully.");
    } catch (e) { setNotice(e instanceof Error ? e.message : "Save failed."); }
    finally { setBusy(false); }
  }
  useEffect(() => { void loadProjects().catch(e => setNotice(e.message)); void loadAgentHistory(); }, []);
  useEffect(() => { if (selected && !listing) void browse(selected); }, [selected]);
  const crumbs = listing?.path ? listing.path.split("/") : [];
  return <section className="coding-layout">
    <div className="coding-heading"><div><div className="eyebrow">LOCAL PROJECT WORKSPACE</div><h1>Build with <em>JARMAR.</em></h1><p>Give one goal and let JARMAR inspect, plan and make safe project changes in one run.</p></div><span className="secure-pill"><ShieldCheck size={14}/> Scoped file access</span></div>
    <div className="project-register">
      <input value={folderPath} onChange={e=>setFolderPath(e.target.value)} placeholder="Absolute folder path (example: C:\\Users\\You\\Projects\\app)" />
      <button onClick={()=>void registerFolder()} disabled={busy || !folderPath.trim()}><Plus size={15}/> Add folder</button>
    </div>
    <div className="oneshot-panel">
      <div><div className="eyebrow">ONE-SHOT AUTONOMOUS TASK</div><h2>Give JARMAR the goal. It handles the steps.</h2><p>It can inspect, search, create and update project files in this registered folder. Existing files get a backup first.</p></div>
      <textarea value={agentTask} onChange={e=>setAgentTask(e.target.value)} placeholder="Example: Inspect this project, find the startup bug, fix it, and update the README." rows={3}/>
      <button onClick={()=>void runOneShot()} disabled={!selected||!agentTask.trim()||agentBusy}><Sparkles size={15}/>{agentBusy?"Working through the task…":"Run task once"}</button>
      {agentBusy&&<button className="secondary-action" onClick={()=>void stopOneShot()} disabled={!activeRunId}>Stop current task</button>}
      <button className="secondary-action" onClick={()=>void runValidation()} disabled={!selected||validationBusy}><ShieldCheck size={15}/>{validationBusy?"Checking…":"Validate project safely"}</button>
      <button className="secondary-action" onClick={()=>void runStaticAnalysis()} disabled={!selected||analysisBusy}><Code2 size={15}/>{analysisBusy?"Analyzing…":"Analyze code safely"}</button>
      {analysisResult&&<div className="oneshot-result">
        <b>Static analysis: {analysisResult.status.toUpperCase()}</b>
        <p>Files checked: {analysisResult.files_checked} · Errors: {analysisResult.errors} · Warnings: {analysisResult.warnings}</p>
        <p>Review-only previews: {analysisResult.fix_preview_count} · Automatic fixes applied: {analysisResult.automatic_fixes_applied}</p>
        <p>Project code executed: {analysisResult.execution_performed?"Yes":"No"}</p>
        {analysisResult.diagnostics.map((item,index)=><div className="analysis-diagnostic" key={item.code+"-"+item.path+"-"+item.line+"-"+index}>
          <b>{item.severity.toUpperCase()} · {item.code}</b><small>{item.path}{item.line?":"+item.line+(item.column?":"+item.column:""):""}</small>
          <p>{item.message}</p>
          {item.fix_suggestion&&<p><strong>Suggestion:</strong> {item.fix_suggestion}</p>}
          {item.preview&&<div className="analysis-preview"><small>REVIEW ONLY — proposed text</small><pre>- {item.preview.before}{"\n"}+ {item.preview.after}</pre></div>}
        </div>)}
        {analysisResult.diagnostics_truncated&&<p>Some diagnostics were omitted because the result limit was reached.</p>}
        {analysisResult.unsupported_languages.length>0&&<p>Built-in analysis checks Python, JSON, HTML, CSS, JavaScript and TypeScript. JavaScript/TypeScript checks are lexical only, not full parsers; other language profiles are not yet analyzed.</p>}
      </div>}
      {validationResult&&<pre className="oneshot-result">{validationResult}</pre>}
      {agentResult&&<pre className="oneshot-result">{agentResult}</pre>}
      <div className="agent-history-head"><b>RECENT TASK HISTORY</b><button onClick={()=>void loadAgentHistory()}>Refresh history</button></div>
      {agentHistory.length>0&&<div className="agent-history">{agentHistory.slice(0,8).map(run=><div className="agent-history-item" key={run.id}><div><b>{run.task}</b><small>{new Date(run.created_at+"Z").toLocaleString()} · {run.steps?.length||0} steps</small></div><span>{run.status}</span></div>)}</div>}
    </div>
    <div className="ide-shell">
      <aside className="file-panel">
        <div className="file-panel-head"><b>PROJECTS</b><button className="icon-btn" onClick={()=>void loadProjects()} title="Refresh"><RefreshCw size={14}/></button></div>
        <select value={selected} onChange={e=>void browse(e.target.value)} aria-label="Select project">
          <option value="">Select project</option>{projects.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <div className="file-panel-head"><b>EXPLORER</b>{listing && <button className="icon-btn" onClick={()=>void browse(selected, listing.path)} title="Refresh files"><RefreshCw size={14}/></button>}</div>
        <div className="breadcrumbs">{listing?.workspace.name || "No folder"}{crumbs.map((part,i)=><span key={i}> / {part}</span>)}</div>
        <div className="file-list">
          {listing?.path && <button className="file-entry" onClick={()=>void browse(selected, crumbs.slice(0,-1).join("/"))}><Folder size={14}/> ..</button>}
          {listing?.entries.map(entry=><button key={entry.path} className={"file-entry " + (filePath===entry.path?"active":"")} onClick={()=>entry.kind==="directory" ? void browse(selected,entry.path) : void openFile(entry.path)}>
            {entry.kind==="directory" ? <Folder size={14}/> : <FileCode2 size={14}/>}<span>{entry.name}</span>{entry.kind==="directory" && <ChevronRight size={12}/>}
          </button>)}
          {!listing && <p className="empty-files">Register a folder to see its files.</p>}
          {listing && listing.entries.length===0 && <p className="empty-files">This folder is empty.</p>}
        </div>
      </aside>
      <div className="editor-panel">
        <div className="editor-toolbar"><span><FileCode2 size={14}/>{filePath || "No file selected"}{dirty && <i> • unsaved</i>}</span><div className="editor-actions"><button onClick={()=>setShowDiff(v=>!v)} disabled={!filePath || !dirty}>{showDiff?"Hide preview":"Preview changes"}</button><button onClick={()=>void loadBackups()} disabled={!filePath}>Backups</button><button onClick={()=>void saveFile()} disabled={!filePath || !dirty || busy}><Save size={14}/> Save</button></div></div>
        {showDiff&&<div className="diff-preview"><div><b>ORIGINAL</b><pre>{originalContent}</pre></div><div><b>PROPOSED</b><pre>{content}</pre></div></div>}
        {showBackups&&<div className="backup-list"><b>BACKUP HISTORY · {filePath}</b>{backups.length?backups.map(item=><div key={item.id}><span>{item.created_at}</span><button onClick={()=>void restoreBackup(item.id)} disabled={busy}>Restore this version</button></div>):<small>No backups found for this file.</small>}</div>}
        <textarea className="code-editor" spellCheck={false} value={content} onChange={e=>{setContent(e.target.value);setDirty(true);}} placeholder="Choose a text file from the explorer to start editing..." />
        <div className="editor-status"><span>{filePath ? "UTF-8 · Local file" : "Ready"}</span><span>{content.length.toLocaleString()} characters</span></div>
      </div>
    </div>
    {notice && <div className="workspace-notice"><AlertCircle size={14}/>{notice}</div>}
    <p className="workspace-footnote"><ShieldCheck size={13}/> JARMAR can only access registered folders. It cannot run shell commands, delete files, publish, or send external messages.</p>
  </section>;
}


function PCControl() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [sharing, setSharing] = useState(false);
  const [message, setMessage] = useState("Screen sharing is off. Start it only when you are ready.");
  async function startScreenPreview() {
    if (!navigator.mediaDevices?.getDisplayMedia) {
      setMessage("Screen capture is unavailable in this browser. Use a supported desktop browser on localhost.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      stream.getVideoTracks()[0]?.addEventListener("ended", () => {
        streamRef.current = null;
        setSharing(false);
        setMessage("Screen sharing stopped by the browser.");
      }, { once: true });
      setSharing(true);
      setMessage("Live preview is local to this browser. JARMAR is not uploading or recording it.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Screen sharing was cancelled or unavailable.");
    }
  }
  function stopScreenPreview() {
    streamRef.current?.getTracks().forEach(track => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setSharing(false);
    setMessage("Screen sharing stopped.");
  }
  useEffect(() => () => {
    streamRef.current?.getTracks().forEach(track => track.stop());
  }, []);
  return <section className="module-page">
    <div className="module-icon"><Laptop size={24}/></div>
    <div className="eyebrow">PC COMPANION · FIRST SAFE MILESTONE</div>
    <h1>PC Control</h1>
    <p>Start a user-approved screen preview. Your browser asks which screen or window to share; nothing starts in the background.</p>
    <div style={{display:"flex",gap:12,flexWrap:"wrap",margin:"22px 0"}}>
      <button onClick={()=>void startScreenPreview()} disabled={sharing}><Laptop size={15}/>{sharing?"Screen preview active":"Share screen preview"}</button>
      <button className="secondary-action" onClick={stopScreenPreview} disabled={!sharing}>Stop sharing</button>
    </div>
    <video ref={videoRef} autoPlay muted playsInline style={{width:"100%",maxHeight:420,background:"#111",borderRadius:14,display:sharing?"block":"none"}} />
    <div className="workspace-notice"><ShieldCheck size={14}/>{message}</div>
    <div className="module-grid">
      <div><b>Available now</b><small>User-triggered screen preview with browser permission and a stop control.</small></div>
      <div><b>Not implemented yet</b><small>AI screen interpretation, mouse/keyboard actions, app allow-lists and action audit history.</small></div>
    </div>
    <p className="workspace-footnote"><ShieldCheck size={13}/> The preview stays in this browser tab. It is not sent to an AI provider, saved, or recorded by this feature.</p>
  </section>;
}


type LanguageInfo = {id:string;name:string;category:string;extensions:string[];toolchains:string[];paradigms:string[];learning_path:Record<string,string[]>};
type ToolchainInfo = {id:string;name:string;available:string[];missing:string[];ready:boolean;status:string};
type LanguageServerInfo = {id:string;available_servers:string[];candidates:string[];status:string;note:string};
type ToolchainProbeInfo = {id:string;name:string;executable:string;available:boolean;version:string|null;status:string;detail:string|null};
type AnalyzerInfo = {id:string;candidates:string[];available:string[];missing:string[];status:string};
function LanguageIntelligence() {
  const [languages,setLanguages]=useState<LanguageInfo[]>([]);
  const [toolchains,setToolchains]=useState<ToolchainInfo[]>([]);
  const [languageServers,setLanguageServers]=useState<LanguageServerInfo[]>([]);
  const [analyzers,setAnalyzers]=useState<AnalyzerInfo[]>([]);
  const [probes,setProbes]=useState<ToolchainProbeInfo[]>([]);
  const [probing,setProbing]=useState(false);
  const [busy,setBusy]=useState(false);
  const [error,setError]=useState("");
  const [filter,setFilter]=useState("");
  async function probeVersions() {
    setProbing(true);setError("");
    try { const result=await api<{languages:ToolchainProbeInfo[]}>("/api/languages/toolchains/probe",{method:"POST",body:JSON.stringify({})}); setProbes(result.languages); }
    catch(e) {setError(e instanceof Error?e.message:"Version probes failed.");}
    finally {setProbing(false);}
  }
  async function refresh() {
    setBusy(true);setError("");
    try {
      const [catalogue,checks,servers,analysisTools]=await Promise.all([
        api<{languages:LanguageInfo[]}>("/api/languages"),
        api<{languages:ToolchainInfo[]}>("/api/languages/toolchains"),
        api<{languages:LanguageServerInfo[]}>("/api/languages/servers"),
        api<{languages:AnalyzerInfo[]}>("/api/languages/analyzers")
      ]);
      setLanguages(catalogue.languages);setToolchains(checks.languages);setLanguageServers(servers.languages);setAnalyzers(analysisTools.languages);
    } catch(e) {setError(e instanceof Error?e.message:"Could not load language intelligence.");}
    finally {setBusy(false);}
  }
  useEffect(()=>{void refresh();},[]);
  const filtered=languages.filter(item=>(item.name+" "+item.category+" "+item.id).toLowerCase().includes(filter.toLowerCase()));
  const readyCount=toolchains.filter(item=>item.ready).length;
  return <section className="coding-layout">
    <div className="coding-heading"><div><div className="eyebrow">MASTER PROGRAMMING KNOWLEDGE</div><h1>Language <em>Intelligence.</em></h1><p>26 language profiles, project detection hints, toolchains, LSP servers and static analyzer discovery.</p></div><div className="coding-actions"><button onClick={()=>void refresh()} disabled={busy}><RefreshCw size={15}/>{busy?"Checking...":"Refresh checks"}</button><button onClick={()=>void probeVersions()} disabled={probing}><Code2 size={15}/>{probing?"Probing...":"Probe versions"}</button></div></div>
    <div className="repo-stats"><div><b>{languages.length}</b><small>Language profiles</small></div><div><b>{readyCount}/26</b><small>At least one tool found</small></div><div><b>Basic → Advanced</b><small>Learning target</small></div><div><b>PATH lookup</b><small>Safe tool check</small></div></div>
    <div className="project-register"><input value={filter} onChange={e=>setFilter(e.target.value)} placeholder="Search a programming language..."/></div>
    {error&&<div className="workspace-notice"><AlertCircle size={14}/>{error}</div>}
    <div className="module-grid">{filtered.map(item=>{
      const status=toolchains.find(x=>x.id===item.id);
      const server=languageServers.find(x=>x.id===item.id);
      const analyzer=analyzers.find(x=>x.id===item.id);
      return <div key={item.id}><b>{item.name}</b><small>{item.category} · {item.paradigms.join(", ")}</small><small>Files: {item.extensions.join(" ")}</small><small>Tools found: {status?.available.join(", ")||"None detected"}</small><small>Missing tools: {status?.missing.join(", ")||"—"}</small><span className={status?.ready?"secure-pill":"workspace-footnote"}>{status?.ready?"Tool available":"Toolchain not detected"}</span><small>LSP server: {server?.available_servers.join(", ")||"Not detected"}</small><small>Server candidates: {server?.candidates.join(", ")||"—"}</small><small>Static analyzers: {analyzer?.available.join(", ")||"None detected"}</small><small>Analyzer candidates: {analyzer?.candidates.join(", ")||"—"}</small>{probes.filter(p=>p.id===item.id).map(p=><small key={p.id}>Version probe: {p.status}{p.version?` · ${p.version}`:""}{p.detail?` · ${p.detail}`:""}</small>)}<details><summary>Beginner → Expert roadmap</summary>{Object.entries(item.learning_path||{}).map(([level,topics])=><div key={level}><b>{level}</b><small>{topics.join(" · ")}</small></div>)}</details></div>;
    })}</div>
    <p className="workspace-footnote"><ShieldCheck size={13}/> Toolchain, LSP and analyzer discovery search PATH only; version probes run fixed version commands. No analyzer or project code is executed and no packages are installed. Actual coding depth depends on the selected AI model, project documentation and available tools.</p>
  </section>;
}


export default function App() {
  const [active, setActive] = useState("AI Chat");
  const [health, setHealth] = useState<Health | null>(null);
  const [model, setModel] = useState<ModelStatus | null>(null);
  const [selectedModel, setSelectedModel] = useState("");
  const [messages, setMessages] = useState<Message[]>([{ role:"assistant", content:"Welcome to JARMAR. Give me one goal and I will handle the permitted steps in one run." }]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showSettings, setShowSettings] = useState(false);

  async function refreshStatus() {
    try {
      const [h,m] = await Promise.all([api<Health>("/api/health"),api<ModelStatus>("/api/models")]);
      setHealth(h); setModel(m); setSelectedModel(current => current || m.default_model_id || m.providers?.[0]?.id || "");
    } catch { setHealth(null); setModel(null); }
  }
  useEffect(()=>{ void refreshStatus(); const id=window.setInterval(()=>void refreshStatus(),12000); return ()=>window.clearInterval(id); },[]);
  async function sendMessage() {
    const message=draft.trim(); if(!message || busy) return;
    setMessages(prev=>[...prev,{role:"user",content:message}]); setDraft(""); setBusy(true); setError("");
    try {
      const data=await api<{reply:string}>("/api/chat",{method:"POST",body:JSON.stringify({message,provider_id:selectedModel||undefined})});
      setMessages(prev=>[...prev,{role:"assistant",content:data.reply}]);
    } catch(e) { setError(e instanceof Error?e.message:"Could not reach JARMAR backend."); }
    finally { setBusy(false); }
  }
  const connectionLabel=health?"Backend connected":"Backend offline";
  const modelLabel=useMemo(()=>model?.providers?.find(p=>p.id===selectedModel)?.model || (model?.configured?"Model configured":"Model not configured"),[model,selectedModel]);
  const moduleInfo:Record<string,{desc:string;items:string[]}> = {
    "GitHub Agent":{desc:"Repository analysis and GitHub workflows are the next integration layer.",items:["Repository tree and code analysis","Branch-aware change proposals","Review before commits and pull requests"]},
    "PC Control":{desc:"Desktop automation will be added only with visible permission prompts.",items:["Screen understanding with user consent","Mouse and keyboard actions with approval","No hidden background control"]},
    "Android Agent":{desc:"Android companion and secure pairing are planned.",items:["QR-based expiring pairing","Encrypted PC-to-phone channel","Revoke paired devices anytime"]},
    "Automations":{desc:"Multi-step tasks will run with clear scopes and approval checkpoints.",items:["Task plans and activity history","Confirm sensitive or destructive steps","Pause and cancel controls"]},
  };
  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Sparkles size={19}/></div><div><b>JARMAR</b><small>PERSONAL AI SYSTEM</small></div><button className="icon-btn collapse"><PanelLeftClose size={17}/></button></div>
      <button className="new-chat" onClick={()=>{setMessages([{role:"assistant",content:"New JARMAR conversation. What are we building today?"}]);setActive("AI Chat");}}><Plus size={16}/> New conversation</button>
      <div className="nav-label">WORKSPACE</div>
      <nav>{nav.map(item=><button key={item.label} className={active===item.label?"nav-item selected":"nav-item"} onClick={()=>setActive(item.label)}><item.icon size={17}/><span>{item.label}</span>{item.label==="AI Chat"&&<i/>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="local-card"><ShieldCheck size={16}/><div><b>Local-first mode</b><small>API bound to localhost</small></div></div><button className="nav-item" onClick={()=>setShowSettings(v=>!v)}><Settings2 size={17}/> Settings</button><div className="profile"><div className="avatar">M</div><div><b>JARMAR User</b><small>Personal workspace</small></div><span className="dots">•••</span></div></div>
    </aside>
    <main className="main">
      <header className="topbar"><div className="crumb">JARMAR <span>/</span> {active}</div><div className="top-actions"><div className={"connection "+(health?"online":"offline")}><span/>{connectionLabel}</div><button className="icon-btn" onClick={()=>setShowSettings(v=>!v)} title="Settings"><Settings2 size={18}/></button></div></header>
      {showSettings&&<section className="settings-panel"><b>Connection settings</b><p>Backend URL: <code>{API}</code></p><p>Selected model: {modelLabel}</p><label className="model-select-label">AI model<select value={selectedModel} onChange={e=>setSelectedModel(e.target.value)}>{(model?.providers||[]).map(p=><option key={p.id} value={p.id}>{p.name} · {p.model}</option>)}</select></label><p className="muted">Configure credentials in your local .env file. JARMAR never displays your API key.</p></section>}
      {(active==="Coding Agent"||active==="Workspace")?<CodingWorkspace selectedModel={selectedModel}/>:active==="Languages"?<LanguageIntelligence/>:active==="GitHub Agent"?<GitHubInspector/>:active==="AI Chat"?(
        <section className="chat-layout">
          <div className="chat-heading"><div><div className="eyebrow"><span className="pulse"/> YOUR AI WORKSPACE</div><h1>What are we building <em>today?</em></h1><p>One workspace for ideas, code, projects and automation.</p></div><div className="model-chip"><Bot size={15}/><span>{modelLabel}</span></div></div>
          <div className="messages">{messages.map((m,i)=><div className={"message "+m.role} key={i}><div className="message-avatar">{m.role==="assistant"?<Sparkles size={16}/>:"Y"}</div><div className="message-body"><div className="message-name">{m.role==="assistant"?"JARMAR Assistant":"You"}</div><p>{m.content}</p></div></div>)}{busy&&<div className="message assistant"><div className="message-avatar"><Sparkles size={16}/></div><div className="message-body"><div className="message-name">JARMAR Assistant</div><p className="typing">Thinking<span>.</span><span>.</span><span>.</span></p></div></div>}{error&&<div className="error-note"><Activity size={15}/>{error}</div>}</div>
          <div className="composer-wrap"><div className="composer"><textarea value={draft} onChange={e=>setDraft(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();void sendMessage();}}} placeholder="Give JARMAR a goal or ask a question..." rows={2}/><div className="composer-footer"><span>Enter to send · Shift + Enter for new line</span><button className="send-btn" onClick={()=>void sendMessage()} disabled={busy||!draft.trim()}><Send size={15}/> Send</button></div></div><div className="privacy-note"><ShieldCheck size={12}/> Provider requests go only to the endpoint you configure.</div></div>
        </section>
      ):active==="PC Control"?<PCControl/>:(
        <section className="module-page"><div className="module-icon"><Sparkles size={24}/></div><div className="eyebrow">JARMAR DEVELOPMENT ROADMAP</div><h1>{active}</h1><p>{moduleInfo[active]?.desc||"This JARMAR module is being prepared."}</p><div className="module-grid">{(moduleInfo[active]?.items||["Connected to the JARMAR AI core","Permission controls","Activity and progress logs"]).map((item,i)=><div key={i}><ShieldCheck/><b>{item}</b><small>{i===0?"Planned capability":"Designed with explicit user control"}</small></div>)}</div></section>
      )}
    </main>
  </div>;
}
