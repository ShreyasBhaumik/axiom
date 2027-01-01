import { useMemo, useState } from 'react';
import {
  Activity, Atom, BarChart3, Beaker, BookOpen, BrainCircuit, ChevronDown,
  ChevronRight, CircleHelp, Command, Database, FileChartColumn, FolderOpen,
  Gauge, GitBranch, Layers3, Menu, Microscope, Plus, Search, Settings2,
  Sigma, SlidersHorizontal, Sparkles, Table2, Upload, Waves, Workflow,
  PanelLeftClose, Bell, MoreHorizontal, ArrowUpRight, Play, Clock3
} from 'lucide-react';
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
  BarChart, Bar
} from 'recharts';

const navGroups = [
  { label: 'WORKSPACE', items: [
    { name: 'Overview', icon: Gauge },
    { name: 'Projects', icon: FolderOpen },
    { name: 'Data explorer', icon: Database },
  ]},
  { label: 'ANALYSIS', items: [
    { name: 'Statistics', icon: BarChart3 },
    { name: 'Visual laboratory', icon: FileChartColumn },
    { name: 'Machine learning', icon: BrainCircuit },
    { name: 'Scientific computing', icon: Atom },
  ]},
  { label: 'BUILD', items: [
    { name: 'Workflow studio', icon: Workflow },
    { name: 'Ask AXIOM', icon: Sparkles },
  ]}
];

const signal = [
  { t: '00:00', v: 22 }, { t: '02:00', v: 27 }, { t: '04:00', v: 24 },
  { t: '06:00', v: 35 }, { t: '08:00', v: 31 }, { t: '10:00', v: 43 },
  { t: '12:00', v: 39 }, { t: '14:00', v: 53 }, { t: '16:00', v: 47 },
  { t: '18:00', v: 61 }, { t: '20:00', v: 55 }, { t: '22:00', v: 68 }
];
const bars = [
  { name: 'North', value: 68 }, { name: 'South', value: 82 },
  { name: 'East', value: 57 }, { name: 'West', value: 74 }
];
const sampleRows = [
  ['OBS-001', 'North', '24.8', '68.2', '12.4', 'Valid'],
  ['OBS-002', 'South', '27.1', '72.5', '18.9', 'Valid'],
  ['OBS-003', 'East', '22.6', '81.3', '9.7', 'Valid'],
  ['OBS-004', 'West', '25.3', '65.8', '21.2', 'Review'],
  ['OBS-005', 'North', '23.9', '74.1', '15.6', 'Valid']
];

function Sidebar({ active, setActive, collapsed, setCollapsed }) {
  return <aside className={`sidebar ${collapsed ? 'collapsed' : ''}`}>
    <div className="brand">
      <div className="brand-mark"><Atom size={21}/></div>
      {!collapsed && <div><div className="brand-name">AXIOM</div><div className="brand-sub">SCIENTIFIC WORKSTATION</div></div>}
      <button className="icon-button sidebar-toggle" onClick={() => setCollapsed(!collapsed)} title="Toggle sidebar"><PanelLeftClose size={16}/></button>
    </div>
    <button className="workspace-switch">
      <div className="workspace-avatar">R</div>
      {!collapsed && <><span><b>Research workspace</b><small>Personal environment</small></span><ChevronDown size={14}/></>}
    </button>
    <div className="nav-scroll">
      {navGroups.map(group => <div className="nav-group" key={group.label}>
        {!collapsed && <div className="nav-label">{group.label}</div>}
        {group.items.map(item => {
          const Icon = item.icon;
          return <button key={item.name} className={`nav-item ${active === item.name ? 'active' : ''}`} onClick={() => setActive(item.name)} title={item.name}>
            <Icon size={17}/>{!collapsed && <span>{item.name}</span>}{!collapsed && item.name === 'Ask AXIOM' && <span className="nav-shortcut">⌘ J</span>}
          </button>;
        })}
      </div>)}
    </div>
    <div className="sidebar-bottom">
      <button className="nav-item" onClick={() => setActive('Documentation')}><BookOpen size={17}/>{!collapsed && 'Documentation'}</button>
      <button className="nav-item" onClick={() => setActive('Settings')}><Settings2 size={17}/>{!collapsed && 'Settings'}</button>
      <div className="user-card"><div className="user-avatar">S</div>{!collapsed && <div><b>Researcher</b><small>Local workspace</small></div>}{!collapsed && <MoreHorizontal size={17}/>}</div>
    </div>
  </aside>;
}

function Metric({ label, value, change, icon: Icon }) {
  return <div className="metric-card">
    <div className="metric-top"><span>{label}</span><Icon size={16}/></div>
    <div className="metric-value">{value}</div>
    <div className="metric-foot"><span className="metric-change">{change}</span><span>vs. previous session</span></div>
  </div>;
}

function Overview() {
  return <div className="page-content">
    <div className="welcome-row">
      <div><div className="eyebrow">THURSDAY, 01 JANUARY 2027 <span className="live-dot"/></div><h1>Research overview</h1><p className="subheading">Your computational environment, at a glance.</p></div>
      <button className="primary-button"><Plus size={16}/> New project</button>
    </div>
    <div className="hero-strip">
      <div className="hero-copy"><div className="hero-kicker"><Sparkles size={14}/> AXIOM WORKSPACE</div><h2>Think deeper.<br/><em>Compute further.</em></h2><p>A unified environment for data, mathematics and scientific discovery.</p><button className="hero-action">Open scientific workspace <ArrowUpRight size={15}/></button></div>
      <div className="hero-graphic"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="orbit orbit-three"/><div className="orbit-core"><Atom size={48} strokeWidth={1}/></div><span className="orbit-tag tag-a">∂ / ∂t</span><span className="orbit-tag tag-b">∫ Ω</span><span className="orbit-tag tag-c">λ = 0.42</span></div>
      <div className="hero-index"><span>ENVIRONMENT</span><b>RESEARCH / 01</b><span>BUILD 0.2 · PREVIEW</span></div>
    </div>
    <div className="section-heading"><div><span className="section-index">01</span><h3>Workspace telemetry</h3></div><button className="quiet-button"><Clock3 size={14}/> Last 30 days <ChevronDown size={13}/></button></div>
    <div className="metrics-grid">
      <Metric label="Active projects" value="08" change="+2" icon={FolderOpen}/>
      <Metric label="Datasets indexed" value="24" change="+6" icon={Database}/>
      <Metric label="Analyses completed" value="136" change="+18" icon={Activity}/>
      <Metric label="Compute sessions" value="42.8 h" change="+12%" icon={Gauge}/>
    </div>
    <div className="main-grid">
      <section className="panel signal-panel">
        <div className="panel-heading"><div><span className="panel-overline">COMPUTATIONAL ACTIVITY</span><h3>Analysis throughput</h3></div><button className="more-button"><MoreHorizontal size={18}/></button></div>
        <div className="chart-legend"><span><i className="legend-line"/>Completed operations</span><span className="muted">Illustrative workspace data</span></div>
        <div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><AreaChart data={signal} margin={{top:8,right:5,left:-22,bottom:0}}><defs><linearGradient id="signalFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#48b9c9" stopOpacity={0.25}/><stop offset="95%" stopColor="#48b9c9" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#202b35" strokeDasharray="3 5" vertical={false}/><XAxis dataKey="t" tick={{fill:'#697783',fontSize:10}} axisLine={false} tickLine={false}/><YAxis tick={{fill:'#697783',fontSize:10}} axisLine={false} tickLine={false}/><Tooltip contentStyle={{background:'#111a22',border:'1px solid #2a3945',borderRadius:8,color:'#e7edf1'}}/><Area type="monotone" dataKey="v" stroke="#55bdca" strokeWidth={2} fill="url(#signalFill)"/></AreaChart></ResponsiveContainer></div>
      </section>
      <section className="panel distribution-panel">
        <div className="panel-heading"><div><span className="panel-overline">DATA DISTRIBUTION</span><h3>Observations by region</h3></div><button className="more-button"><MoreHorizontal size={18}/></button></div>
        <div className="chart-legend"><span><i className="legend-block"/>Records</span><span className="muted">Sample dataset</span></div>
        <div className="bar-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={bars} margin={{top:10,right:4,left:-24,bottom:0}}><CartesianGrid stroke="#202b35" strokeDasharray="3 5" vertical={false}/><XAxis dataKey="name" tick={{fill:'#81909b',fontSize:10}} axisLine={false} tickLine={false}/><YAxis tick={{fill:'#697783',fontSize:10}} axisLine={false} tickLine={false}/><Tooltip contentStyle={{background:'#111a22',border:'1px solid #2a3945',borderRadius:8}}/><Bar dataKey="value" fill="#3d8795" radius={[3,3,0,0]} barSize={25}/></BarChart></ResponsiveContainer></div>
      </section>
    </div>
    <div className="section-heading lower-heading"><div><span className="section-index">02</span><h3>Recent research activity</h3></div><button className="quiet-button">View activity <ArrowUpRight size={14}/></button></div>
    <section className="panel activity-panel">
      <div className="activity-row"><div className="activity-icon cyan"><Database size={17}/></div><div className="activity-main"><b>Environmental observations</b><span>Dataset imported · 4 variables · CSV</span></div><span className="activity-status ready">READY</span><time>12 min ago</time><ChevronRight size={15}/></div>
      <div className="activity-row"><div className="activity-icon violet"><Sigma size={17}/></div><div className="activity-main"><b>Correlation structure analysis</b><span>Pearson coefficient matrix · 6 variables</span></div><span className="activity-status complete">COMPLETE</span><time>Yesterday</time><ChevronRight size={15}/></div>
      <div className="activity-row"><div className="activity-icon amber"><Waves size={17}/></div><div className="activity-main"><b>Wave propagation model</b><span>Numerical experiment · PDE solver</span></div><span className="activity-status draft">DRAFT</span><time>2 days ago</time><ChevronRight size={15}/></div>
    </section>
    <div className="footnote"><span>AXIOM COMPUTATIONAL ENVIRONMENT</span><span>LOCAL PREVIEW DATA · NOT LIVE TELEMETRY</span><span>BUILD 0.2.0</span></div>
  </div>;
}

function DataExplorer() {
  return <div className="page-content">
    <div className="welcome-row"><div><div className="eyebrow">WORKSPACE / DATA</div><h1>Data explorer</h1><p className="subheading">Inspect, understand and prepare your research data.</p></div><button className="primary-button"><Upload size={15}/> Import dataset</button></div>
    <div className="data-toolbar"><div className="dataset-title"><div className="file-icon"><Table2 size={18}/></div><div><b>environmental_observations.csv</b><small>Sample dataset · Updated just now</small></div></div><div className="toolbar-actions"><button className="quiet-button"><SlidersHorizontal size={14}/> Filter</button><button className="quiet-button"><Search size={14}/> Find</button></div></div>
    <div className="metrics-grid data-metrics"><Metric label="Observations" value="180" change="Loaded" icon={Database}/><Metric label="Variables" value="05" change="Detected" icon={Layers3}/><Metric label="Missing values" value="03" change="1.7% of cells" icon={Activity}/><Metric label="Duplicate rows" value="00" change="No duplicates" icon={Gauge}/></div>
    <section className="panel table-panel"><div className="panel-heading"><div><span className="panel-overline">DATA PREVIEW</span><h3>First five observations</h3></div><span className="table-count">01—05 OF 180</span></div><div className="table-scroll"><table><thead><tr>{['ID','REGION','TEMPERATURE °C','HUMIDITY %','RAINFALL MM','QUALITY'].map(x=><th key={x}>{x}</th>)}</tr></thead><tbody>{sampleRows.map(row=><tr key={row[0]}>{row.map((cell,i)=><td key={i}>{i===5?<span className={`quality ${cell.toLowerCase()}`}>{cell}</span>:cell}</td>)}</tr>)}</tbody></table></div><div className="table-footer"><span>Showing sample records for interface preview.</span><button className="quiet-button">Explore schema <ArrowUpRight size={13}/></button></div></section>
    <div className="section-heading"><div><span className="section-index">03</span><h3>Variable profile</h3></div></div><div className="profile-grid">{[['temperature_c','FLOAT','180','22.6 – 27.1'],['humidity_pct','FLOAT','180','65.8 – 81.3'],['rainfall_mm','FLOAT','180','9.7 – 21.2'],['region','CATEGORY','4','North · South · East · West']].map((v,i)=><div className="profile-card" key={v[0]}><div className="profile-top"><span>{v[0]}</span><span className="type-tag">{v[1]}</span></div><b>{v[2]} <small>values</small></b><div className="profile-range">{v[3]}</div><div className="profile-track"><i style={{width:`${[72,86,55,100][i]}%`}}/></div></div>)}</div>
  </div>;
}

function Placeholder({ title }) {
  const Icon = title === 'Statistics' ? Sigma : title === 'Machine learning' ? BrainCircuit : title === 'Scientific computing' ? Atom : title === 'Workflow studio' ? Workflow : title === 'Ask AXIOM' ? Sparkles : title === 'Visual laboratory' ? FileChartColumn : Microscope;
  return <div className="page-content"><div className="eyebrow">AXIOM WORKSPACE / MODULE</div><h1>{title}</h1><p className="subheading">A dedicated scientific workspace is being assembled.</p><div className="module-empty panel"><div className="module-emblem"><Icon size={30}/></div><span className="panel-overline">MODULE INITIALISATION</span><h2>{title}</h2><p>This module will connect to the AXIOM computational engine as we build out the workstation.</p><div className="module-progress"><span/><span/><span/><span/></div><small>INTERFACE FOUNDATION · BUILD 0.2</small></div></div>;
}

export default function App() {
  const [active, setActive] = useState('Overview');
  const [collapsed, setCollapsed] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const page = useMemo(() => active === 'Overview' ? <Overview/> : active === 'Data explorer' ? <DataExplorer/> : <Placeholder title={active}/>, [active]);
  return <div className="app-shell">
    <Sidebar active={active} setActive={setActive} collapsed={collapsed} setCollapsed={setCollapsed}/>
    <main className="main-area">
      <header className="topbar"><div className="breadcrumbs"><span>AXIOM</span><ChevronRight size={13}/><b>{active}</b></div><div className="topbar-right"><button className="search-trigger" onClick={()=>setSearchOpen(!searchOpen)}><Search size={15}/><span>Search workspace</span><kbd>⌘ K</kbd></button><button className="icon-button"><Bell size={17}/><i className="notification-dot"/></button><div className="topbar-divider"/><div className="system-state"><span className="live-dot"/> SYSTEM READY</div></div></header>
      {searchOpen && <div className="search-popover"><Search size={16}/><input autoFocus placeholder="Search modules, projects and datasets..." onKeyDown={e=>e.key==='Escape'&&setSearchOpen(false)}/><kbd>ESC</kbd></div>}
      {page}
    </main>
  </div>;
}