import React, { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  GitCompareArrows,
  Layers,
  Flame,
  MapPin,
  BarChart3,
  Database,
  Settings,
  Menu,
  X,
  Search,
  Bell,
  Calendar,
  ExternalLink,
  AlertTriangle,
} from 'lucide-react';
import { CivicLogoMark } from '../assets/CivicMark';
import { api, API_BASE } from '../services/api';

const NAV_ITEMS = [
  { to: '/admin', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/admin/semantic', label: 'Semantic Analysis', icon: GitCompareArrows },
  { to: '/admin/clusters', label: 'Incident Clusters', icon: Layers },
  { to: '/admin/priority', label: 'Priority Intelligence', icon: Flame },
  { to: '/admin/geo', label: 'Geographic Intelligence', icon: MapPin },
  { to: '/admin/evaluation', label: 'Model Evaluation', icon: BarChart3 },
  { to: '/admin/datasets', label: 'Dataset Management', icon: Database },
  { to: '/admin/settings', label: 'Settings', icon: Settings },
];

export default function AdminLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [health, setHealth] = useState(null);
  const [notifOpen, setNotifOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    api
      .health()
      .then(setHealth)
      .catch(() => setHealth({ status: 'offline', model: { ready: false } }));
  }, []);

  const todayStr = new Date().toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });

  const handleGlobalSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    navigate(`/admin/clusters?q=${encodeURIComponent(searchQuery.trim())}`);
    setSearchQuery('');
  };

  const modelReady = health?.model?.ready;

  const sidebarContent = (
    <div className="flex h-full flex-col bg-forest text-white">
      <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
        <Link to="/" className="flex items-center gap-2.5">
          <CivicLogoMark className="h-8 w-8" />
          <div className="leading-tight">
            <p className="font-display text-sm font-bold text-white">CivicSense AI</p>
            <p className="text-[10px] font-medium text-mint/70">Admin Console</p>
          </div>
        </Link>
        <button
          onClick={() => setSidebarOpen(false)}
          className="rounded-lg p-1 text-mint/80 hover:bg-white/10 lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-mint text-forest shadow-sm'
                  : 'text-mint/80 hover:bg-white/10 hover:text-white'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-white/10 p-4 space-y-3">
        <div className="rounded-lg bg-white/10 p-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-mint/75">AI Engine</span>
            <span className="flex items-center gap-1.5 font-semibold text-white">
              <span
                className={`h-2 w-2 rounded-full ${
                  modelReady
                    ? 'bg-emerald-400'
                    : health?.status === 'offline'
                    ? 'bg-red-400'
                    : 'bg-amberwarm'
                }`}
              />
              {modelReady ? 'Ready' : health?.status === 'offline' ? 'Offline' : 'Standby'}
            </span>
          </div>
          <p className="mt-1 truncate text-[11px] text-mint/65">all-MiniLM-L6-v2</p>
        </div>
        <Link
          to="/report"
          className="flex items-center justify-center gap-1.5 rounded-lg border border-white/20 px-3 py-2 text-xs font-medium text-mint/90 hover:bg-white/10"
        >
          <ExternalLink className="h-3.5 w-3.5" /> Citizen Portal
        </Link>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-surface text-slateink">
      {/* Desktop sidebar */}
      <aside className="no-print hidden w-64 shrink-0 lg:block lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {sidebarOpen && (
        <div className="no-print fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#0C2A25]/45"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative z-10 w-64 max-w-[82vw]">{sidebarContent}</aside>
        </div>
      )}

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="no-print sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-[#DCE5E0] bg-white px-4 sm:px-6">
          <div className="flex items-center gap-3 flex-1 max-w-lg">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slateink-muted hover:bg-surface-subtle lg:hidden"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <form onSubmit={handleGlobalSearch} className="relative hidden flex-1 sm:block">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slateink-soft" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search clusters, wards, or complaints…"
                aria-label="Global cluster search"
                className="w-full rounded-lg border border-[#DCE5E0] bg-surface py-2 pl-9 pr-3 text-sm placeholder:text-slateink-soft focus:border-forest focus:bg-white focus:outline-none"
              />
            </form>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <span className="hidden items-center gap-1.5 rounded-lg bg-surface-subtle px-2.5 py-1.5 text-xs font-medium text-slateink-muted md:inline-flex">
              <Calendar className="h-3.5 w-3.5" /> {todayStr}
            </span>

            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((o) => !o)}
                className="relative rounded-lg p-2 text-slateink-muted hover:bg-surface-subtle hover:text-forest"
                aria-label="System notifications"
              >
                <Bell className="h-5 w-5" />
                {!modelReady && (
                  <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-amberwarm" />
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-72 rounded-xl border border-[#DCE5E0] bg-white p-3 shadow-elevated">
                  <p className="text-xs font-bold text-forest">System Status</p>
                  <div className="mt-2 space-y-2 text-xs text-slateink-muted">
                    <p>
                      Complaints loaded:{' '}
                      <strong className="text-forest tabular-nums">{health?.complaints_count ?? '—'}</strong>
                    </p>
                    <p>
                      Embedded vectors:{' '}
                      <strong className="text-forest tabular-nums">{health?.embedded_count ?? '—'}</strong>
                    </p>
                    <p>
                      Model status:{' '}
                      <strong className="text-forest">
                        {modelReady ? 'Ready (all-MiniLM-L6-v2)' : health?.model?.status || 'Unknown'}
                      </strong>
                    </p>
                  </div>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2 border-l border-[#DCE5E0] pl-3">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-mint font-display text-xs font-bold text-forest">
                MA
              </div>
              <div className="hidden leading-tight sm:block">
                <p className="text-xs font-semibold text-forest">Municipal Admin</p>
                <p className="text-[10px] text-slateink-soft">Analyst View</p>
              </div>
            </div>
          </div>
        </header>

        {health?.status === 'offline' && (
          <div className="no-print mx-4 mt-4 flex items-center gap-2 rounded-xl border border-[#F5C2C0] bg-[#FEF3F2] px-4 py-2.5 text-xs font-medium text-[#912018] sm:mx-6">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            {API_BASE
              ? `Backend API unreachable at ${API_BASE}. Verify the hosted FastAPI service is running and allows this Vercel origin via CORS.`
              : 'Backend API unreachable on port 8000. Start FastAPI (`uvicorn main:app --reload`) to enable live AI clustering and persistence.'}
          </div>
        )}

        <main className="print-full mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
