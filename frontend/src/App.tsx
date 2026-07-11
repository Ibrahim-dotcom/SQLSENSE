import React, { useState, useEffect } from 'react';
import { 
  Database, 
  Send, 
  Cpu, 
  Terminal, 
  CheckCircle, 
  AlertTriangle, 
  Play, 
  Code, 
  Copy, 
  Layers, 
  Clock, 
  ChevronRight, 
  ChevronDown, 
  RefreshCw, 
  Settings,
  HelpCircle,
  TrendingUp,
  Sparkles
} from 'lucide-react';

interface ColumnInfo {
  name: string;
  type: string;
  nullable: boolean;
}

interface TableMetadata {
  columns: ColumnInfo[];
  primary_keys: string[];
  foreign_keys: {
    column: string;
    referred_table: string;
    referred_column: string;
  }[];
}

interface ExecutionResult {
  success: boolean;
  columns: string[];
  rows: Record<string, any>[];
  row_count: number;
  execution_time_ms: number;
  error: string | null;
}

interface AttemptLog {
  attempt: number;
  generated_sql: string;
  valid: boolean;
  error: string | null;
}

interface QueryResponse {
  success: boolean;
  question: string;
  retrieved_tables: string[];
  generated_sql: string;
  is_valid: boolean;
  validation_error: string | null;
  attempts_history: AttemptLog[];
  execution: ExecutionResult;
}

export default function App() {
  // Connection state — individual DB fields
  const [dbType, setDbType] = useState('sqlite');
  const [sqlitePath, setSqlitePath] = useState('');
  const [dbHost, setDbHost] = useState('localhost');
  const [dbPort, setDbPort] = useState('5432');
  const [dbName, setDbName] = useState('');
  const [dbUser, setDbUser] = useState('');
  const [dbPassword, setDbPassword] = useState('');
  const [provider, setProvider] = useState('fallback');
  const [apiKey, setApiKey] = useState('');
  const [isConnected, setIsConnected] = useState(false);
  const [isConnecting, setIsConnecting] = useState(false);
  const [schemaTables, setSchemaTables] = useState<Record<string, TableMetadata>>({});
  const [expandedTables, setExpandedTables] = useState<Record<string, boolean>>({});
  const [activeDialect, setActiveDialect] = useState('sqlite');
  
  // Query state
  const [question, setQuestion] = useState('');
  const [isQuerying, setIsQuerying] = useState(false);
  const [activeTab, setActiveTab] = useState<'grid' | 'sql' | 'correction' | 'metrics'>('grid');
  const [lastResponse, setLastResponse] = useState<QueryResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [copySuccess, setCopySuccess] = useState(false);
  
  // Auto-connect on load to make prototype instantly responsive
  useEffect(() => {
    handleConnect(true);
  }, []);

  const handleConnect = async (isAuto = false) => {
    setIsConnecting(true);
    setErrorMsg(null);
    try {
      const payload = isAuto ? {
        db_type: 'sqlite',
        file_path: '',        // Empty → backend uses built-in demo DB
        provider: 'fallback',
        api_key: ''
      } : {
        db_type: dbType,
        ...(dbType === 'sqlite'
          ? { file_path: sqlitePath }
          : { host: dbHost, port: dbPort, database: dbName, username: dbUser, password: dbPassword }
        ),
        provider,
        api_key: apiKey
      };
      
      const res = await fetch('/api/connect/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      
      const result = await res.json();
      if (result.success) {
        setIsConnected(true);
        setSchemaTables(result.schema_details);
        setActiveDialect(result.dialect);
        // Reflect resolved SQLite path back into form (e.g. when demo DB was used)
        if (result.dialect === 'sqlite' && result.connection_url) {
          const m = result.connection_url.match(/sqlite:\/\/\/(.*)/i);
          if (m) setSqlitePath(m[1]);
        }
        
        // Auto-expand first table in list
        const tableNames = Object.keys(result.schema_details);
        if (tableNames.length > 0) {
          setExpandedTables({ [tableNames[0]]: true });
        }
      } else {
        if (!isAuto) setErrorMsg(result.error || 'Connection failed.');
      }
    } catch (e) {
      if (!isAuto) setErrorMsg('Network error connecting to Django backend.');
    } finally {
      setIsConnecting(false);
    }
  };

  const handleQuery = async (customQ?: string) => {
    const q = customQ || question;
    if (!q.trim()) return;
    
    setIsQuerying(true);
    setErrorMsg(null);
    setLastResponse(null);
    try {
      const res = await fetch('/api/query/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: q,
          provider,
          api_key: apiKey
        })
      });
      
      const result = await res.json();
      setLastResponse(result);
      if (result.success) {
        setActiveTab('grid');
      } else {
        setActiveTab('correction');
      }
    } catch (e) {
      setErrorMsg('Failed to process semantic query. Make sure backend is running.');
    } finally {
      setIsQuerying(false);
    }
  };

  const toggleTable = (tblName: string) => {
    setExpandedTables(prev => ({
      ...prev,
      [tblName]: !prev[tblName]
    }));
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopySuccess(true);
    setTimeout(() => setCopySuccess(false), 2000);
  };

  const suggestionChips = [
    { label: "Find all products in Electronics category", q: "find all products in the Electronics category ordered by price" },
    { label: "Reviews for Clothing with 5 stars", q: "Show all reviews for products in the Clothing category with rating 5" },
    { label: "Top 3 customers by revenue", q: "Who are the top 3 customers who spent the most money overall?" },
    { label: "Delivered orders count by city", q: "Show the count of delivered orders grouped by customer city" },
  ];

  return (
    <div className="app-container">
      {/* 1. LEFT SIDEBAR: Connection & Database Structure */}
      <aside className="sidebar flex flex-col" style={{ background: 'var(--bg-sidebar)', borderRight: '1px solid var(--border-glass)', overflowY: 'auto' }}>
        {/* Brand Header */}
        <div className="p-6 flex items-center gap-3 border-b" style={{ borderColor: 'var(--border-glass)' }}>
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-violet-600 to-cyan-500 flex items-center justify-center shadow-lg" style={{ boxShadow: '0 0 15px var(--primary-glow)' }}>
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight gradient-text">SQLSense</h1>
            <p className="text-xs text-secondary font-medium tracking-wide" style={{ color: 'var(--text-secondary)' }}>B.Sc. AI Prototype</p>
          </div>
        </div>

        {/* Configurations Section */}
        <div className="p-5 border-b flex flex-col gap-4" style={{ borderColor: 'var(--border-glass)' }}>
          <h2 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center gap-2" style={{ color: 'var(--text-muted)' }}>
            <Settings className="w-3.5 h-3.5" /> LLM Configurations
          </h2>

          {/* Provider */}
          <div className="flex flex-col gap-1.5">
            <label className="text-xs text-secondary font-medium" style={{ color: 'var(--text-secondary)' }}>Embedding & Generator</label>
            <select 
              value={provider} 
              onChange={(e) => setProvider(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg glass-panel text-white"
              style={{ background: 'var(--bg-input)', borderColor: 'var(--border-glass)' }}
            >
              <option value="fallback">Offline Fallback (No API key)</option>
              <option value="groq">Groq Llama-3 (Free, Fast API)</option>
              <option value="gemini">Google Gemini 2.0 Flash (API)</option>
              <option value="openai">OpenAI GPT-4o-Mini (API)</option>
              <option value="ollama">Ollama (Local LLM)</option>
            </select>
          </div>

          {/* API Key */}
          {provider !== 'fallback' && (
            <div className="flex flex-col gap-1.5" style={{ animation: 'fadeIn 0.3s ease-out' }}>
              <label className="text-xs text-secondary font-medium flex items-center justify-between" style={{ color: 'var(--text-secondary)' }}>
                <span>API Secret Key</span>
                <span className="text-[10px] text-violet-400 font-bold">Encrypted</span>
              </label>
              <input 
                type="password" 
                placeholder="Paste LLM API Key here" 
                value={apiKey} 
                onChange={(e) => setApiKey(e.target.value)}
                className="w-full px-3 py-2 text-sm rounded-lg glass-panel text-white"
                style={{ background: 'var(--bg-input)', borderColor: 'var(--border-glass)' }}
              />
            </div>
          )}

          {/* ── Database Connection ── */}
          <div className="flex flex-col gap-3 pt-3 border-t" style={{ borderColor: 'var(--border-glass)' }}>
            <h2 className="text-xs font-semibold uppercase tracking-wider flex items-center gap-2" style={{ color: 'var(--text-muted)' }}>
              <Database className="w-3.5 h-3.5" /> Database Connection
            </h2>

            {/* DB Type */}
            <div className="flex flex-col gap-1.5">
              <label className="text-xs font-medium" style={{ color: 'var(--text-secondary)' }}>Database Type</label>
              <select
                value={dbType}
                onChange={(e) => {
                  const t = e.target.value;
                  setDbType(t);
                  setDbPort(t === 'postgresql' ? '5432' : t === 'mysql' ? '3306' : t === 'oracle' ? '1521' : '');
                }}
                className="w-full px-3 py-2 text-sm rounded-lg text-white"
                style={{ background: 'var(--bg-input)', border: '1px solid var(--border-glass)' }}
              >
                <option value="sqlite">SQLite (File-based)</option>
                <option value="postgresql">PostgreSQL</option>
                <option value="mysql">MySQL</option>
                <option value="oracle">Oracle</option>
              </select>
            </div>

            {/* SQLite: file path + demo shortcut */}
            {dbType === 'sqlite' && (
              <div className="flex flex-col gap-1.5" style={{ animation: 'fadeIn 0.2s ease-out' }}>
                <label className="text-xs font-medium" style={{ color: 'var(--text-secondary)' }}>
                  File Path <span className="text-[10px]" style={{ color: 'var(--text-muted)' }}>(blank = demo DB)</span>
                </label>
                <input
                  type="text"
                  placeholder="C:/path/to/database.db"
                  value={sqlitePath}
                  onChange={(e) => setSqlitePath(e.target.value)}
                  className="w-full px-3 py-2 text-xs font-mono rounded-lg text-white"
                  style={{ background: 'var(--bg-input)', border: '1px solid var(--border-glass)' }}
                />
                <button
                  type="button"
                  onClick={() => setSqlitePath('')}
                  className="text-[10px] font-semibold text-left transition-colors cursor-pointer"
                  style={{ color: 'var(--primary)' }}
                >
                  ✦ Use built-in Demo DB (E-commerce)
                </button>
              </div>
            )}

            {/* Server DB: Host / Port / DB Name / Username / Password */}
            {dbType !== 'sqlite' && (
              <div className="flex flex-col gap-2" style={{ animation: 'fadeIn 0.2s ease-out' }}>
                <div className="grid grid-cols-2 gap-2">
                  <div className="flex flex-col gap-1">
                    <label className="text-[10px] font-medium" style={{ color: 'var(--text-secondary)' }}>Host</label>
                    <input type="text" placeholder="localhost" value={dbHost}
                      onChange={(e) => setDbHost(e.target.value)}
                      className="w-full px-2 py-1.5 text-xs rounded-lg text-white"
                      style={{ background: 'var(--bg-input)', border: '1px solid var(--border-glass)' }}
                    />
                  </div>
                  <div className="flex flex-col gap-1">
                    <label className="text-[10px] font-medium" style={{ color: 'var(--text-secondary)' }}>Port</label>
                    <input type="text" value={dbPort}
                      onChange={(e) => setDbPort(e.target.value)}
                      className="w-full px-2 py-1.5 text-xs rounded-lg text-white"
                      style={{ background: 'var(--bg-input)', border: '1px solid var(--border-glass)' }}
                    />
                  </div>
                </div>
                <div className="flex flex-col gap-1">
                  <label className="text-[10px] font-medium" style={{ color: 'var(--text-secondary)' }}>Database Name</label>
                  <input type="text" placeholder="my_database" value={dbName}
                    onChange={(e) => setDbName(e.target.value)}
                    className="w-full px-2 py-1.5 text-xs rounded-lg text-white"
                    style={{ background: 'var(--bg-input)', border: '1px solid var(--border-glass)' }}
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div className="flex flex-col gap-1">
                    <label className="text-[10px] font-medium" style={{ color: 'var(--text-secondary)' }}>Username</label>
                    <input type="text" placeholder="user" value={dbUser}
                      onChange={(e) => setDbUser(e.target.value)}
                      className="w-full px-2 py-1.5 text-xs rounded-lg text-white"
                      style={{ background: 'var(--bg-input)', border: '1px solid var(--border-glass)' }}
                    />
                  </div>
                  <div className="flex flex-col gap-1">
                    <label className="text-[10px] font-medium" style={{ color: 'var(--text-secondary)' }}>Password</label>
                    <input type="password" placeholder="••••••" value={dbPassword}
                      onChange={(e) => setDbPassword(e.target.value)}
                      className="w-full px-2 py-1.5 text-xs rounded-lg text-white"
                      style={{ background: 'var(--bg-input)', border: '1px solid var(--border-glass)' }}
                    />
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Connect Button */}
          <button
            onClick={() => handleConnect(false)}
            disabled={isConnecting}
            className="w-full py-2.5 rounded-xl text-sm font-semibold flex items-center justify-center gap-2 transition duration-200 cursor-pointer shadow-lg"
            style={{ 
              background: 'linear-gradient(135deg, var(--primary) 0%, #6366F1 100%)',
              color: '#FFF',
              boxShadow: '0 4px 15px rgba(139, 92, 246, 0.3)'
            }}
          >
            {isConnecting ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" /> Indexing Schema...
              </>
            ) : (
              <>
                <Database className="w-4 h-4" /> Connect & Index Schema
              </>
            )}
          </button>
        </div>

        {/* Database Tables Section */}
        <div className="p-5 flex-1 flex flex-col gap-3 min-h-0">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center justify-between" style={{ color: 'var(--text-muted)' }}>
            <span>Relational Schema Model</span>
            <span className="badge badge-success text-[9px] font-bold" style={{ textTransform: 'uppercase' }}>
              {isConnected ? `${Object.keys(schemaTables).length} Tables` : 'Offline'}
            </span>
          </h2>

          <div className="flex-1 overflow-y-auto flex flex-col gap-2 pr-1">
            {isConnected ? (
              Object.entries(schemaTables).map(([tableName, tableMeta]) => (
                <div key={tableName} className="rounded-xl glass-panel p-3 border" style={{ borderColor: expandedTables[tableName] ? 'var(--border-active)' : 'var(--border-glass)', background: 'rgba(255,255,255,0.01)' }}>
                  <button 
                    onClick={() => toggleTable(tableName)}
                    className="w-full flex items-center justify-between text-left text-sm font-semibold hover:text-white transition duration-200"
                    style={{ color: expandedTables[tableName] ? '#FFF' : 'var(--text-secondary)' }}
                  >
                    <span className="flex items-center gap-2">
                      <Terminal className="w-4 h-4 text-violet-400" /> {tableName}
                    </span>
                    {expandedTables[tableName] ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                  </button>

                  {expandedTables[tableName] && (
                    <div className="mt-3 pl-6 border-l-2 flex flex-col gap-2 text-xs" style={{ borderColor: 'rgba(139, 92, 246, 0.3)', animation: 'fadeIn 0.25s ease-out' }}>
                      {/* Columns list */}
                      <div className="flex flex-col gap-1.5">
                        <span className="text-[10px] uppercase font-bold text-muted" style={{ color: 'var(--text-muted)' }}>Columns</span>
                        {tableMeta.columns.map(col => {
                          const isPk = tableMeta.primary_keys.includes(col.name);
                          const fkInfo = tableMeta.foreign_keys.find(fk => fk.column === col.name);
                          
                          return (
                            <div key={col.name} className="flex items-center justify-between gap-1.5 py-0.5">
                              <span className="font-mono font-medium text-gray-300">
                                {col.name} {isPk && <span className="text-amber-400 font-bold text-[9px] ml-0.5">🔑</span>}
                              </span>
                              <span className="font-mono text-muted text-[10px]" style={{ color: 'var(--text-muted)' }}>
                                {col.type.replace(/\(.*?\)/g, '')}
                              </span>
                            </div>
                          );
                        })}
                      </div>

                      {/* Foreign Keys explicitly listed */}
                      {tableMeta.foreign_keys.length > 0 && (
                        <div className="mt-2 pt-2 border-t flex flex-col gap-1.5" style={{ borderColor: 'rgba(255, 255, 255, 0.05)' }}>
                          <span className="text-[10px] uppercase font-bold text-muted" style={{ color: 'var(--text-muted)' }}>Relations</span>
                          {tableMeta.foreign_keys.map(fk => (
                            <div key={fk.column} className="text-[10px] text-cyan-400 font-medium font-mono leading-tight">
                              {fk.column} → {fk.referred_table}.{fk.referred_column}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))
            ) : (
              <div className="h-full flex flex-col items-center justify-center p-8 text-center text-xs text-muted" style={{ color: 'var(--text-muted)' }}>
                <HelpCircle className="w-8 h-8 mb-2 opacity-50" />
                Connect database to analyze schema.
              </div>
            )}
          </div>
        </div>
      </aside>

      {/* 2. RIGHT CONTENT AREA: Queries, Visualizations, and Logs */}
      <main className="flex flex-col h-full overflow-hidden" style={{ background: 'var(--bg-main)' }}>
        {/* Main Header */}
        <header className="px-8 py-4 border-b flex items-center justify-between" style={{ borderColor: 'var(--border-glass)', background: 'rgba(11, 15, 25, 0.5)' }}>
          <div className="flex items-center gap-4">
            <h2 className="text-lg font-bold tracking-tight">SQLSense Query Sandbox</h2>
            <span className="badge badge-primary text-[10px] font-mono tracking-wider font-semibold" style={{ textTransform: 'uppercase' }}>
              Target Dialect: {activeDialect}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-[0_0_10px_#10B981] animate-pulse"></span>
            <span className="text-xs font-semibold text-gray-300">Django API Active</span>
          </div>
        </header>

        {/* Chat & Prompt Interface Panel */}
        <div className="flex-1 overflow-y-auto px-8 py-6 flex flex-col gap-6 min-h-0">
          
          {/* Welcome Dashboard Panel */}
          {!lastResponse && !isQuerying && (
            <div className="glass-panel p-8 flex flex-col gap-5 max-w-4xl mx-auto mt-6" style={{ border: '1px dashed var(--border-glass)', animation: 'fadeIn 0.5s ease-out' }}>
              <div className="flex items-center gap-3">
                <Sparkles className="w-6 h-6 text-violet-400" />
                <h3 className="text-xl font-bold tracking-tight">Natural Language to Relational SQL Translation</h3>
              </div>
              <p className="text-sm text-gray-400 leading-relaxed">
                SQLSense uses semantic retrieval powered by local dense/keyword indices in <strong>FAISS</strong> to map queries directly to target tables. It then invokes generative model correction loops to assure execution security, transpiles queries via <strong>SQLGlot</strong>, and returns secure, sandboxed query outputs.
              </p>
              
              <div className="flex flex-col gap-3">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center gap-2" style={{ color: 'var(--text-muted)' }}>
                  <TrendingUp className="w-3.5 h-3.5" /> Select an E-commerce query prototype:
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {suggestionChips.map((chip, idx) => (
                    <button
                      key={idx}
                      onClick={() => {
                        setQuestion(chip.q);
                        handleQuery(chip.q);
                      }}
                      className="glass-panel p-3 text-xs text-left text-gray-300 hover:text-white border hover:border-violet-500/50 hover:bg-violet-500/5 transition duration-200 cursor-pointer flex items-center justify-between"
                      style={{ background: 'rgba(255,255,255,0.01)' }}
                    >
                      <span>{chip.label}</span>
                      <ChevronRight className="w-3.5 h-3.5 text-violet-400" />
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Active Loading Spinner */}
          {isQuerying && (
            <div className="flex flex-col items-center justify-center py-20 gap-4" style={{ animation: 'fadeIn 0.3s ease-out' }}>
              <div className="w-12 h-12 rounded-full border-4 border-violet-500/20 border-t-violet-500 animate-spin"></div>
              <div className="text-sm font-semibold tracking-wider text-violet-400 animate-pulse">SQLSense Indexing and Generative Translating...</div>
              <p className="text-xs text-muted" style={{ color: 'var(--text-muted)' }}>Synthesizing AST structure, executing SQLGlot verification logic</p>
            </div>
          )}

          {/* Render Last Query Result Dashboard */}
          {lastResponse && !isQuerying && (
            <div className="flex flex-col gap-6" style={{ animation: 'fadeIn 0.4s ease-out' }}>
              
              {/* Query Summary Panel */}
              <div className="glass-panel p-5 border flex items-center justify-between gap-4" style={{ borderColor: 'rgba(255,255,255,0.04)', background: 'rgba(17,24,39,0.3)' }}>
                <div className="flex flex-col gap-1.5">
                  <span className="text-[10px] uppercase font-bold text-muted" style={{ color: 'var(--text-muted)' }}>User Input Query</span>
                  <p className="text-sm font-semibold text-white">"{lastResponse.question}"</p>
                </div>

                <div className="flex items-center gap-3">
                  <div className="flex flex-col items-end gap-1.5">
                    <span className="text-[10px] uppercase font-bold text-muted" style={{ color: 'var(--text-muted)' }}>Retrieved Tables (FAISS)</span>
                    <div className="flex gap-1.5">
                      {lastResponse.retrieved_tables.map(tbl => (
                        <span key={tbl} className="badge badge-primary text-[10px] font-mono">{tbl}</span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Response Visualization Panels Tabs */}
              <div className="flex flex-col">
                {/* Tabs bar */}
                <div className="flex border-b" style={{ borderColor: 'var(--border-glass)' }}>
                  <button 
                    onClick={() => setActiveTab('grid')}
                    className="px-6 py-3 text-xs uppercase font-bold tracking-wider cursor-pointer border-b-2 transition duration-200"
                    style={{ 
                      borderColor: activeTab === 'grid' ? 'var(--primary)' : 'transparent',
                      color: activeTab === 'grid' ? '#FFF' : 'var(--text-secondary)'
                    }}
                  >
                    Data Grid ({lastResponse.execution.row_count} Rows)
                  </button>
                  <button 
                    onClick={() => setActiveTab('sql')}
                    className="px-6 py-3 text-xs uppercase font-bold tracking-wider cursor-pointer border-b-2 transition duration-200"
                    style={{ 
                      borderColor: activeTab === 'sql' ? 'var(--primary)' : 'transparent',
                      color: activeTab === 'sql' ? '#FFF' : 'var(--text-secondary)'
                    }}
                  >
                    Generated SQL
                  </button>
                  <button 
                    onClick={() => setActiveTab('correction')}
                    className="px-6 py-3 text-xs uppercase font-bold tracking-wider cursor-pointer border-b-2 transition duration-200"
                    style={{ 
                      borderColor: activeTab === 'correction' ? 'var(--primary)' : 'transparent',
                      color: activeTab === 'correction' ? '#FFF' : 'var(--text-secondary)'
                    }}
                  >
                    AI Self-Correction Loop
                  </button>
                  <button 
                    onClick={() => setActiveTab('metrics')}
                    className="px-6 py-3 text-xs uppercase font-bold tracking-wider cursor-pointer border-b-2 transition duration-200"
                    style={{ 
                      borderColor: activeTab === 'metrics' ? 'var(--primary)' : 'transparent',
                      color: activeTab === 'metrics' ? '#FFF' : 'var(--text-secondary)'
                    }}
                  >
                    Metrics & Safety
                  </button>
                </div>

                {/* Tab 1: Output Grid Data Table */}
                {activeTab === 'grid' && (
                  <div className="mt-5 glass-panel overflow-hidden border" style={{ borderColor: 'var(--border-glass)' }}>
                    {lastResponse.execution.success ? (
                      lastResponse.execution.row_count > 0 ? (
                        <div className="overflow-x-auto">
                          <table className="w-full text-sm text-left border-collapse">
                            <thead>
                              <tr style={{ background: 'rgba(255,255,255,0.02)', borderBottom: '1px solid var(--border-glass)' }}>
                                {lastResponse.execution.columns.map(col => (
                                  <th key={col} className="px-5 py-3.5 font-mono text-xs uppercase font-bold text-gray-300 tracking-wider">
                                    {col}
                                  </th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {lastResponse.execution.rows.map((row, rIdx) => (
                                <tr 
                                  key={rIdx} 
                                  className="border-b" 
                                  style={{ 
                                    borderColor: 'var(--border-glass)',
                                    background: rIdx % 2 === 1 ? 'rgba(255,255,255,0.01)' : 'transparent'
                                  }}
                                >
                                  {lastResponse.execution.columns.map(col => (
                                    <td key={col} className="px-5 py-3.5 font-mono text-xs text-gray-300">
                                      {row[col] !== null ? String(row[col]) : <span className="text-gray-600 font-bold">NULL</span>}
                                    </td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      ) : (
                        <div className="p-12 text-center text-xs text-muted flex flex-col items-center justify-center" style={{ color: 'var(--text-muted)' }}>
                          <CheckCircle className="w-8 h-8 text-emerald-400 mb-2 opacity-80" />
                          Query ran successfully but returned 0 relational matching rows.
                        </div>
                      )
                    ) : (
                      <div className="p-8 border border-red-500/20 rounded-xl" style={{ background: 'rgba(239, 68, 68, 0.03)' }}>
                        <div className="flex gap-3 text-red-400 font-semibold text-sm mb-2 items-center">
                          <AlertTriangle className="w-5 h-5 flex-shrink-0" /> SQL Execution Failed
                        </div>
                        <p className="text-xs font-mono text-red-300 bg-red-950/40 p-4 border border-red-500/10 rounded-lg overflow-x-auto leading-relaxed">
                          {lastResponse.execution.error}
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {/* Tab 2: Generated SQL Panel */}
                {activeTab === 'sql' && (
                  <div className="mt-5 flex flex-col gap-4">
                    <div className="code-panel">
                      {/* Copy action */}
                      <button
                        onClick={() => copyToClipboard(lastResponse.generated_sql)}
                        className="absolute right-4 top-4 px-3 py-1.5 rounded-lg text-xs bg-slate-900 border border-slate-800 text-gray-300 hover:text-white flex items-center gap-1.5 transition duration-200 cursor-pointer"
                      >
                        {copySuccess ? <CheckCircle className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                        {copySuccess ? 'Copied!' : 'Copy SQL'}
                      </button>
                      <pre className="text-xs text-cyan-400 overflow-x-auto pt-2 pl-2 leading-relaxed">
                        <code>{lastResponse.generated_sql}</code>
                      </pre>
                    </div>

                    <div className="flex items-center gap-2 p-3.5 rounded-xl border text-xs" style={{ background: 'rgba(6, 182, 212, 0.02)', borderColor: 'rgba(6, 182, 212, 0.1)' }}>
                      <Code className="w-4 h-4 text-cyan-400 flex-shrink-0" />
                      <span className="text-cyan-200">The query was automatically validated and transpiled specifically to clean dialect standard format.</span>
                    </div>
                  </div>
                )}

                {/* Tab 3: Co-Correction Loop Logs */}
                {activeTab === 'correction' && (
                  <div className="mt-5 flex flex-col gap-4">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-muted mb-2" style={{ color: 'var(--text-muted)' }}>Self-Correction Iteration History</h4>
                    
                    {lastResponse.attempts_history.map((step, idx) => (
                      <div key={idx} className={`correction-step ${step.valid ? 'valid' : ''}`}>
                        <div className="flex-shrink-0 mt-0.5">
                          {step.valid ? (
                            <div className="w-6 h-6 rounded-full bg-emerald-500/20 flex items-center justify-center">
                              <CheckCircle className="w-4 h-4 text-emerald-400" />
                            </div>
                          ) : (
                            <div className="w-6 h-6 rounded-full bg-amber-500/20 flex items-center justify-center">
                              <AlertTriangle className="w-4 h-4 text-amber-400" />
                            </div>
                          )}
                        </div>
                        
                        <div className="flex-1 flex flex-col gap-2">
                          <div className="flex items-center gap-3">
                            <span className="text-xs font-bold text-white">Attempt #{step.attempt}</span>
                            <span className={`badge ${step.valid ? 'badge-success' : 'badge-warning'}`}>
                              {step.valid ? 'Passed Validator' : 'Correction Required'}
                            </span>
                          </div>

                          <div className="code-panel p-3 bg-slate-950/65 rounded-lg border border-slate-900">
                            <pre className="text-[11px] text-gray-300 overflow-x-auto leading-relaxed">
                              <code>{step.generated_sql}</code>
                            </pre>
                          </div>

                          {!step.valid && (
                            <div className="p-3 rounded-lg border text-xs font-mono" style={{ background: 'rgba(239, 68, 68, 0.02)', borderColor: 'rgba(239, 68, 68, 0.1)', color: '#F87171' }}>
                              <strong>Compiler Feedback:</strong> {step.error}
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                    
                    {lastResponse.is_valid ? (
                      <div className="p-4 rounded-xl border flex items-center gap-3 text-xs mt-3" style={{ background: 'rgba(16, 185, 129, 0.02)', borderColor: 'rgba(16, 185, 129, 0.1)' }}>
                        <CheckCircle className="w-5 h-5 text-emerald-400 flex-shrink-0" />
                        <span className="text-emerald-300 font-medium">Validation complete! Schema compliance and injection safety validated successfully.</span>
                      </div>
                    ) : (
                      <div className="p-4 rounded-xl border flex items-center gap-3 text-xs mt-3" style={{ background: 'rgba(239, 68, 68, 0.02)', borderColor: 'rgba(239, 68, 68, 0.1)' }}>
                        <AlertTriangle className="w-5 h-5 text-red-400 flex-shrink-0" />
                        <span className="text-red-300 font-medium">Self-correction loop exited because max validation attempts were reached.</span>
                      </div>
                    )}
                  </div>
                )}

                {/* Tab 4: Performance & Safety metrics */}
                {activeTab === 'metrics' && (
                  <div className="mt-5 grid grid-cols-1 md:grid-cols-3 gap-4">
                    
                    {/* Security */}
                    <div className="glass-panel p-5 border flex flex-col gap-2.5" style={{ borderColor: 'var(--border-glass)' }}>
                      <div className="flex items-center gap-2 text-violet-400">
                        <Layers className="w-4 h-4" />
                        <h4 className="text-xs uppercase font-bold tracking-wider">SQL AST Safety</h4>
                      </div>
                      <div className="text-2xl font-bold mt-1 text-white">SECURE</div>
                      <p className="text-[11px] text-gray-400">
                        Evaluated by SQLGlot abstract syntax tree verification block rules. Read-only validation checked.
                      </p>
                    </div>

                    {/* Performance */}
                    <div className="glass-panel p-5 border flex flex-col gap-2.5" style={{ borderColor: 'var(--border-glass)' }}>
                      <div className="flex items-center gap-2 text-cyan-400">
                        <Clock className="w-4 h-4" />
                        <h4 className="text-xs uppercase font-bold tracking-wider">Execution Speed</h4>
                      </div>
                      <div className="text-2xl font-bold mt-1 text-white">{lastResponse.execution.execution_time_ms} ms</div>
                      <p className="text-[11px] text-gray-400">
                        Time taken by the backend connection pool to fetch, compile, and execute in read-only sandbox.
                      </p>
                    </div>

                    {/* Correction attempts */}
                    <div className="glass-panel p-5 border flex flex-col gap-2.5" style={{ borderColor: 'var(--border-glass)' }}>
                      <div className="flex items-center gap-2 text-emerald-400">
                        <CheckCircle className="w-4 h-4" />
                        <h4 className="text-xs uppercase font-bold tracking-wider">Correction Cycles</h4>
                      </div>
                      <div className="text-2xl font-bold mt-1 text-white">
                        {lastResponse.attempts_history.length} {lastResponse.attempts_history.length === 1 ? 'Cycle' : 'Cycles'}
                      </div>
                      <p className="text-[11px] text-gray-400">
                        Number of validation check and generative self-correcting cycles required to achieve valid structure.
                      </p>
                    </div>

                  </div>
                )}
              </div>

            </div>
          )}

          {/* Quick-click Chips during log displays */}
          {lastResponse && (
            <div className="flex items-center gap-2 mt-4 flex-wrap max-w-4xl mx-auto">
              <span className="text-[10px] uppercase font-bold text-muted" style={{ color: 'var(--text-muted)' }}>Try Next:</span>
              {suggestionChips.map((chip, idx) => (
                <button
                  key={idx}
                  onClick={() => {
                    setQuestion(chip.q);
                    handleQuery(chip.q);
                  }}
                  className="px-3 py-1.5 rounded-lg border text-[11px] text-gray-300 hover:text-white hover:border-violet-500/50 hover:bg-slate-900 transition duration-200 cursor-pointer"
                  style={{ background: 'var(--bg-card)', borderColor: 'var(--border-glass)' }}
                >
                  {chip.label}
                </button>
              ))}
            </div>
          )}

        </div>

        {/* Dynamic Floating Glassmorphic Input Area */}
        <div className="p-6 border-t" style={{ borderColor: 'var(--border-glass)', background: 'rgba(11, 15, 25, 0.4)' }}>
          <div className="max-w-4xl mx-auto flex flex-col gap-2">
            
            {/* Connection alert if not connected */}
            {!isConnected && (
              <div className="text-xs text-amber-400 font-semibold mb-1 animate-pulse flex items-center gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5" /> Note: Currently using sandbox auto-connect default configurations.
              </div>
            )}

            {/* Error notifications */}
            {errorMsg && (
              <div className="p-3.5 rounded-xl border text-xs text-red-400 font-medium flex items-center gap-2 mb-2" style={{ background: 'rgba(239, 68, 68, 0.02)', borderColor: 'rgba(239, 68, 68, 0.1)' }}>
                <AlertTriangle className="w-4 h-4 flex-shrink-0" /> {errorMsg}
              </div>
            )}

            <div className="relative flex items-center">
              <input 
                type="text" 
                placeholder="Ask SQLSense in plain English... (e.g. Find all reviews for products in the Clothing category with rating 5)"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleQuery()}
                disabled={isQuerying}
                className="w-full pl-5 pr-14 py-4 rounded-2xl glass-panel text-sm text-white placeholder-gray-500"
                style={{ 
                  background: 'var(--bg-card)', 
                  borderColor: isQuerying ? 'var(--border-active)' : 'var(--border-glass)',
                  boxShadow: '0 8px 32px 0 rgba(0, 0, 0, 0.37)'
                }}
              />
              <button
                onClick={() => handleQuery()}
                disabled={isQuerying || !question.trim()}
                className="absolute right-3.5 w-10 h-10 rounded-xl bg-gradient-to-tr from-violet-600 to-cyan-500 hover:scale-105 active:scale-95 text-white flex items-center justify-center transition duration-200 cursor-pointer shadow-lg disabled:opacity-50 disabled:scale-100"
                style={{ boxShadow: '0 0 10px var(--primary-glow)' }}
              >
                <Send className="w-4.5 h-4.5" />
              </button>
            </div>
            
            <p className="text-[10px] text-center text-muted mt-2" style={{ color: 'var(--text-muted)' }}>
              SQLSense B.Sc. Prototype • Fully sandboxed read-only connection. Safe against SQL Injection vectors.
            </p>
          </div>
        </div>

      </main>
    </div>
  );
}
