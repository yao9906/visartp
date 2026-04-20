import React, { useState, useEffect, useCallback } from 'react';
import Papa from 'papaparse';
import { AgentRole, AgentLog, VisualizationState, WorkflowNode } from './types';
import { COMPLEX_TEST_DATA } from './constants';
import AgentConsole from './components/AgentConsole';
import D3Renderer from './components/D3Renderer';
import LintReportComponent from './components/LintReport';
import { LintReport, runDesignLint } from './services/lintService';
import RAGGraphInspector from './components/RAGGraphInspector';

// ── inline style helpers ──
const S = {
  app: { height: '100vh', display: 'flex', flexDirection: 'column' as const, background: 'var(--bg-app)', overflow: 'hidden' },
  header: {
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
    padding: '0 20px', height: '50px', flexShrink: 0,
    background: 'var(--bg-surface)',
    borderBottom: '1px solid var(--border-base)',
    boxShadow: '0 1px 0 var(--border-base)',
    zIndex: 40,
  },
  logoMark: {
    width: '30px', height: '30px', borderRadius: '9px',
    background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
    boxShadow: '0 2px 8px rgba(91,110,245,0.3)',
    flexShrink: 0,
  },
  logoTitle: { fontSize: '15px', fontWeight: 800, color: 'var(--text-primary)', letterSpacing: '-0.3px', lineHeight: 1 },
  logoSub: { fontSize: '9px', color: 'var(--text-muted)', letterSpacing: '0.1em', textTransform: 'uppercase' as const, marginTop: '1px' },
  promptBar: {
    padding: '10px 20px', flexShrink: 0,
    background: 'var(--bg-surface)',
    borderBottom: '1px solid var(--border-base)',
    display: 'flex', gap: '10px', alignItems: 'center',
    zIndex: 30,
  },
  main: { display: 'grid', gridTemplateColumns: '272px 1fr 272px', gap: '12px', padding: '12px', flexGrow: 1, minHeight: 0 },
  panel: {
    background: 'var(--bg-surface)', border: '1px solid var(--border-base)',
    borderRadius: '12px', overflow: 'hidden',
    display: 'flex', flexDirection: 'column' as const, height: '100%',
  },
  panelHeader: {
    padding: '9px 13px', flexShrink: 0,
    borderBottom: '1px solid var(--border-base)',
    background: 'var(--bg-subtle)',
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
  },
  panelBody: { flexGrow: 1, minHeight: 0, overflowY: 'auto' as const, padding: '12px' },
};

const App: React.FC = () => {
  const [data, setData] = useState<any[]>(COMPLEX_TEST_DATA);
  const [userInputPrompt, setUserInputPrompt] = useState<string>('');
  const [history, setHistory] = useState<WorkflowNode[]>([]);
  const [activeNodeId, setActiveNodeId] = useState<string | null>(null);
  
  const [state, setState] = useState<VisualizationState>({
    originalPrompt: '', standardCode: '', critique: '', refinedCode: '',
    isGenerating: false, logs: [], retrievedItems: [],
    ruleHits: { design: [], color: [], interaction: [] }, hoveredCategory: null,
  });
  
  const [feedbackInput, setFeedbackInput] = useState('');
  const [lintReport, setLintReport] = useState<LintReport | null>(null);
  const [lastRuntimeError, setLastRuntimeError] = useState<string | null>(null);
  const [activePanel, setActivePanel] = useState<'rag' | 'data'>('rag');

  // Trigger Lint Evaluation after D3Renderer paints
  useEffect(() => {
    if (state.refinedCode) {
      const timer = setTimeout(async () => {
        const container = document.getElementById("enhanced-viz");
        if (container) {
          try {
             // Pass code, container, original prompt, and data
             const report = await runDesignLint(state.refinedCode, container, state.originalPrompt, data, {});
             setLintReport(report);
          } catch(e) { console.error("Lint error", e); }
        }
      }, 800); // give D3 time to render
      return () => clearTimeout(timer);
    }
  }, [state.refinedCode, state.originalPrompt, data]);

  // Backend session ID
  const sessionId = React.useMemo(() => `session_${Date.now()}`, []);

  const safeStringify = (obj: any) => { try { return JSON.stringify(obj, null, 2); } catch { return '// Circular structure'; } };

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]; if (!file) return;
    const reset = () => setState(prev => ({ ...prev, standardCode: '', refinedCode: '', critique: '', logs: [], retrievedItems: [], ruleHits: { design: [], color: [], interaction: [] }, ragTrace: undefined }));
    const reader = new FileReader();
    reader.onload = (e) => {
      const content = e.target?.result as string;
      if (file.name.toLowerCase().endsWith('.csv')) {
        Papa.parse(content, {
          header: true, dynamicTyping: true, skipEmptyLines: true,
          complete: (r) => { if (!r.errors.length || r.data.length) { setData(r.data); reset(); } }
        });
      } else {
        try { const json = JSON.parse(content); if (Array.isArray(json)) { setData(json); reset(); } } catch { alert('Failed to parse JSON.'); }
      }
    };
    reader.readAsText(file);
  };

  const addNode = useCallback((role: AgentRole, label: string, parentId: string | null, snapshot: WorkflowNode['snapshot']) => {
    const newNode: WorkflowNode = { id: `node_${Date.now()}_${Math.random().toString(36).substr(2, 4)}`, parentId, label, role, snapshot, timestamp: Date.now() };
    setHistory(prev => [...prev, newNode]); setActiveNodeId(newNode.id); return newNode.id;
  }, []);

  const handleSelectNode = (nodeId: string) => {
    const node = history.find(n => n.id === nodeId); if (!node) return;
    setActiveNodeId(nodeId); setState(prev => ({ ...prev, ...node.snapshot, isGenerating: false }));
  };

  const runWorkflow = async (overridePrompt?: string) => {
    const promptToUse = overridePrompt || userInputPrompt.trim() || 'Map the hierarchical relationships between innovation hubs.';
    
    setState(prev => ({ 
      ...prev, originalPrompt: promptToUse, isGenerating: true, 
      logs: [...prev.logs, { role: AgentRole.GENERATOR, content: "Sending request to Multi-Agent Backend...", timestamp: Date.now() }] 
    }));
    
    try {
      const response = await fetch("http://localhost:8000/process_visualization", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: sessionId,
          user_prompt: promptToUse,
          data_profile: JSON.stringify({ columns: Object.keys(data[0] || {}), sample: data.slice(0,3) })
        })
      });

      if (!response.ok) throw new Error("Backend server error");
      const result = await response.json();

      const newLogs = [
        ...state.logs,
        { role: AgentRole.GENERATOR, content: `Generated Data Insight: ${result.insight}`, timestamp: Date.now() },
        { role: AgentRole.CRITIC, content: `Critic Score: ${result.critic_score}. Feedback: ${result.critic_feedback || "Passed."}`, timestamp: Date.now() }
      ];

      addNode(AgentRole.REFINER, overridePrompt ? 'Iteration' : 'Visualization', activeNodeId, { 
        standardCode: '', critique: result.critic_feedback, refinedCode: result.code, retrievedItems: [], ruleHits: { design: [], color: [], interaction: [] }, logs: newLogs, analysis: { insight: result.insight, nextSteps: "" } 
      });

      setState(prev => ({ 
        ...prev, 
        refinedCode: result.code, 
        critique: result.critic_feedback || "Backend logic fully approved the design.",
        logs: newLogs, 
        analysis: { insight: result.insight, nextSteps: "" },
        // Mock ragTrace based on generator tools or simple dummy if missing from backend
        ragTrace: result.trace || {
           query: promptToUse,
           root_nodes: [
             { id: "task1", label: "Retrieve Best Practices" },
             { id: "task2", label: "Apply D3 Templates" }
           ],
           traversed_edges: [
             { source: "UserQuery", target: "task1" },
             { source: "task1", target: "tech_color" },
             { source: "task2", target: "tech_layout" }
           ]
        }
      }));

    } catch (err) {
      setState(prev => ({ ...prev, logs: [...prev.logs, { role: AgentRole.GENERATOR, content: 'Error connecting to backend: ' + (err as Error).message, timestamp: Date.now() }] }));
    } finally { 
      setState(prev => ({ ...prev, isGenerating: false })); 
    }
  };

  const handleUserRefine = async () => {
    if (!feedbackInput.trim() || state.isGenerating) return;
    const feedback = feedbackInput; setFeedbackInput('');
    await runWorkflow(`REFINEMENT: ${feedback}`);
  };

  const handleAutoRepair = async () => {
    if (!lintReport || state.isGenerating) return;
    
    setState(prev => ({
      ...prev,
      logs: [...prev.logs, { role: AgentRole.GENERATOR, content: "Initializing Design Auto-Repair sequence...", timestamp: Date.now() }]
    }));

    // Collect all violations for the prompt
    const violations = [
        ...lintReport.staticViolations.map(v => v.message),
        ...lintReport.runtimeViolations.map(v => v.message),
        ...lintReport.constraintViolations.map(v => v.message)
    ].filter(Boolean).join("; ");

    const repairPrompt = `
SYSTEM AUDIT ACTION: AUTO-REPAIR
Quality Score: ${lintReport.score}/100

[CURRENT BROKEN CODE]:
\`\`\`javascript
${state.refinedCode}
\`\`\`

[RUNTIME ERROR]:
${lastRuntimeError || "No explicit runtime crash detected, but design violations found."}

[VIOLATIONS TO FIX]:
${violations}

Please analyze the error and the code, then return the full corrected D3 code in JSON format. Ensure all D3 best practices and robustness rules are followed.
`.trim();
    
    await runWorkflow(repairPrompt);
  };

  return (
    <div style={S.app}>
      <header style={S.header}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '11px' }}>
          <div style={S.logoMark}>
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
          </div>
          <div>
            <div style={S.logoTitle}>VisArt</div>
            <div style={S.logoSub}>Multi-Agent Backend Architecture</div>
          </div>
        </div>
      </header>

      <div style={S.promptBar}>
        <div style={{ position: 'relative', flexGrow: 1 }}>
          <input
            type="text" value={userInputPrompt}
            onChange={(e) => setUserInputPrompt(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && runWorkflow()}
            placeholder="Describe your visualization..."
            className="vis-input"
            style={{ paddingLeft: '14px' }}
          />
        </div>
        <button className="btn-primary" onClick={() => runWorkflow()} disabled={state.isGenerating}>
          {state.isGenerating ? "Processing..." : "Run Multi-Agent Pipeline"}
        </button>
      </div>

      <main style={S.main}>
        {/* ═══ LEFT PANEL ═══ */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', minHeight: 0 }}>
          <div style={{ display: 'flex', gap: '3px', background: 'var(--bg-muted)', borderRadius: '9px', padding: '3px', flexShrink: 0 }}>
            {(['rag', 'data'] as const).map(tab => (
              <button key={tab} onClick={() => setActivePanel(tab)}
                className={`tab-btn ${activePanel === tab ? 'active' : ''}`}>
                {tab === 'rag' ? '⊛ RAG Trace' : '⊞ Data Feed'}
              </button>
            ))}
          </div>

          <div className="card" style={{ flexGrow: 1, minHeight: 0, display: 'flex', flexDirection: 'column', padding: '12px', gap: '8px' }}>
            {activePanel === 'data' ? (
              <>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexShrink: 0 }}>
                  <span className="section-label">Dataset</span>
                  <label style={{ cursor: 'pointer' }}>
                    <span className="btn-secondary" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                      Import CSV / JSON
                    </span>
                    <input type="file" accept=".json,.csv" style={{ display: 'none' }} onChange={handleFileUpload} />
                  </label>
                </div>
                <div className="code-block custom-scrollbar" style={{ flexGrow: 1, minHeight: 0, overflowY: 'auto' }}>
                  {safeStringify(data.slice(0, 10))}
                  {data.length > 10 && <div style={{ color: 'var(--text-placeholder)', marginTop: '4px', fontSize: '8px' }}>... {data.length - 10} more rows</div>}
                </div>
              </>
            ) : (
              <div style={{ flexGrow: 1, minHeight: 0, borderRadius: '8px', overflow: 'hidden' }}>
                <RAGGraphInspector trace={state.ragTrace} />
              </div>
            )}
          </div>
        </div>

        {/* ═══ CENTER PANEL ═══ */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', minHeight: 0 }}>
          <div style={{ flexGrow: 4, minHeight: 0, borderRadius: '12px', overflow: 'hidden' }}>
            <D3Renderer
              key={`${activeNodeId}_${state.refinedCode.length}_${history.length}`}
              title="VisArt Rendering" containerId="enhanced-viz"
              code={state.refinedCode} data={data}
              isLoading={state.isGenerating}
              onHover={(cat) => setState(s => ({ ...s, hoveredCategory: cat }))}
              onError={(err) => setLastRuntimeError(err)}
              hoveredCategory={state.hoveredCategory}
            />
          </div>

          {state.analysis && (
            <div className="card" style={{ flexShrink: 0, padding: '12px', display: 'flex', gap: '12px', minHeight: '120px', maxHeight: '175px' }}>
              <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: '5px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px', flexShrink: 0 }}>
                  <span style={{ fontWeight: 900, color: 'var(--accent-primary)', fontSize: '12px' }}>◎</span>
                  <span className="section-label" style={{ color: 'var(--accent-primary)' }}>AI Insight</span>
                </div>
                <div className="analysis-prose custom-scrollbar" style={{ flex: 1, overflowY: 'auto', paddingRight: '4px' }}>
                  {state.analysis.insight}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* ═══ RIGHT PANEL ═══ */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', minHeight: 0 }}>
          <div style={{ flexGrow: 1, minHeight: 0, borderRadius: '12px', overflow: 'hidden' }}>
            <AgentConsole nodes={history} activeNodeId={activeNodeId} onSelectNode={handleSelectNode} isGenerating={state.isGenerating} currentLogs={state.logs} />
          </div>

          {/* SCORING MECHANISM DISPLAY */}
          <div style={{ flexShrink: 0 }}>
            <LintReportComponent report={lintReport} onAutoRepair={handleAutoRepair} />
          </div>

          <div className="card" style={{ flexShrink: 0, padding: '12px', display: 'flex', flexDirection: 'column', gap: '8px', minHeight: '210px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexShrink: 0 }}>
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="var(--color-emerald)" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><path d="M9 3H5a2 2 0 00-2 2v4m6-6h10a2 2 0 012 2v4M9 3v18m0 0h10a2 2 0 002-2V9M9 21H5a2 2 0 01-2-2V9m0 0h18" /></svg>
              <span className="section-label" style={{ color: 'var(--color-emerald)' }}>Scientific Audit (From Backend)</span>
            </div>
            <div className="custom-scrollbar" style={{
              flexGrow: 1, overflowY: 'auto', minHeight: 0,
              background: 'var(--bg-subtle)', borderRadius: '8px', padding: '8px 10px',
              border: '1px solid var(--border-base)',
              fontSize: '10px', lineHeight: 1.7, color: 'var(--text-secondary)',
            }}>
              {state.critique ? state.critique : <span style={{ color: 'var(--text-placeholder)', fontStyle: 'italic' }}>Run the pipeline to see the scientific analysis...</span>}
            </div>
            <div style={{ position: 'relative', flexShrink: 0 }}>
              <textarea
                value={feedbackInput}
                onChange={(e) => setFeedbackInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleUserRefine()}
                placeholder="Request a refinement... (Enter to send)"
                className="vis-textarea"
                style={{ height: '56px' }}
              />
              <button onClick={handleUserRefine} className="btn-icon" style={{ position: 'absolute', right: '7px', bottom: '7px' }}>
                <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
                </svg>
              </button>
            </div>
          </div>
        </div>
      </main>

      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
};

export default App;
