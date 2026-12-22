import React from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { ShieldCheck, FilePlus2, LayoutDashboard } from 'lucide-react';
import { CivicLogoMark } from '../assets/CivicMark';

export default function PublicLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-surface text-slateink">
      <header className="sticky top-0 z-30 border-b border-[#DCE5E0] bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <CivicLogoMark className="h-9 w-9" />
            <div className="leading-tight">
              <p className="font-display text-base font-bold text-forest">CivicSense AI</p>
              <p className="text-[11px] font-medium text-slateink-soft">Civic Incident Intelligence</p>
            </div>
          </Link>

          <nav className="hidden items-center gap-6 text-sm font-medium md:flex">
            <NavLink
              to="/"
              end
              className={({ isActive }) =>
                isActive ? 'text-forest font-semibold' : 'text-slateink-muted hover:text-forest'
              }
            >
              Overview
            </NavLink>
            <NavLink
              to="/report"
              className={({ isActive }) =>
                isActive ? 'text-forest font-semibold' : 'text-slateink-muted hover:text-forest'
              }
            >
              Citizen Portal
            </NavLink>
            <a href="/#how-it-works" className="text-slateink-muted hover:text-forest">
              How It Works
            </a>
          </nav>

          <div className="flex items-center gap-2">
            <Link
              to="/report"
              className="inline-flex items-center gap-1.5 rounded-lg border border-mint-border bg-mint px-3 py-2 text-xs font-semibold text-forest transition-colors hover:bg-mint-strong sm:text-sm"
            >
              <FilePlus2 className="h-4 w-4" />
              <span className="hidden sm:inline">Report Issue</span>
              <span className="sm:hidden">Report</span>
            </Link>
            <Link
              to="/admin"
              className="inline-flex items-center gap-1.5 rounded-lg bg-forest px-3.5 py-2 text-xs font-semibold text-white transition-colors hover:bg-forest-light sm:text-sm"
            >
              <LayoutDashboard className="h-4 w-4" />
              <span className="hidden sm:inline">Admin Console</span>
              <span className="sm:hidden">Admin</span>
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-[#DCE5E0] bg-white">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-3">
          <div>
            <div className="flex items-center gap-2.5">
              <CivicLogoMark className="h-8 w-8" />
              <span className="font-display text-base font-bold text-forest">CivicSense AI</span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slateink-muted">
              Semantic duplicate incident detection and intelligent complaint clustering
              platform built for transparent, faster municipal decision-making.
            </p>
            <p className="mt-2 text-xs font-medium italic text-forest">
              “Every Complaint Matters. Every Pattern Reveals. Every Insight Drives Action.”
            </p>
          </div>

          <div>
            <h4 className="font-display text-sm font-bold text-forest">Navigation</h4>
            <ul className="mt-3 space-y-2 text-sm text-slateink-muted">
              <li><Link to="/" className="hover:text-forest">Landing Page</Link></li>
              <li><Link to="/report" className="hover:text-forest">Citizen Complaint Portal</Link></li>
              <li><Link to="/admin" className="hover:text-forest">Admin Intelligence Dashboard</Link></li>
              <li><Link to="/admin/evaluation" className="hover:text-forest">Model Evaluation</Link></li>
            </ul>
          </div>

          <div>
            <h4 className="font-display text-sm font-bold text-forest">Civic Service Contact</h4>
            <p className="mt-3 text-sm text-slateink-muted">
              Municipal Innovation Desk (Prototype Placeholder)<br />
              civicsense-desk@example.gov.in<br />
              Powered by SentenceTransformers · FastAPI · React
            </p>
            <div className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-mint px-2.5 py-1 text-[11px] font-medium text-forest">
              <ShieldCheck className="h-3.5 w-3.5" /> Decision-support prototype
            </div>
          </div>
        </div>
        <div className="border-t border-surface-subtle py-4 text-center text-xs text-slateink-soft">
          © 2026 CivicSense AI · Demonstration datasets are clearly labeled as synthetic.
        </div>
      </footer>
    </div>
  );
}
