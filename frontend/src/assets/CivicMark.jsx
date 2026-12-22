import React from 'react';

export function CivicLogoMark({ className = 'h-8 w-8' }) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <rect width="40" height="40" rx="10" fill="#123B35" />
      <circle cx="14" cy="15" r="3.2" fill="#EAF5F0" />
      <circle cx="26" cy="13" r="3.2" fill="#E8A94B" />
      <circle cx="21" cy="26" r="3.8" fill="#EAF5F0" />
      <path
        d="M16.8 14.6L22.9 13.4M15.4 17.8L19.1 23.1M24.8 15.8L22.5 22.8"
        stroke="#EAF5F0"
        strokeOpacity="0.6"
        strokeWidth="1.8"
        strokeLinecap="round"
      />
      <circle cx="20" cy="19.5" r="10.5" stroke="#EAF5F0" strokeOpacity="0.22" strokeWidth="1.2" />
    </svg>
  );
}

export function SmartCityHeroVisual() {
  return (
    <div className="relative mx-auto w-full max-w-lg rounded-2xl border border-mint-border bg-white p-5 shadow-elevated">
      <div className="mb-3 flex items-center justify-between border-b border-surface-subtle pb-3">
        <div className="flex items-center gap-2">
          <span className="h-2.5 w-2.5 rounded-full bg-forest" />
          <span className="text-xs font-semibold text-forest">Semantic Cluster Network</span>
        </div>
        <span className="rounded-full bg-mint px-2.5 py-0.5 text-[11px] font-semibold text-forest">
          all-MiniLM-L6-v2
        </span>
      </div>

      <svg
        viewBox="0 0 460 280"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="w-full"
        role="img"
        aria-label="Illustration of citizen complaints grouping into semantic incident clusters across a city grid"
      >
        {/* Subtle city grid lines */}
        <g stroke="#E4ECE8" strokeWidth="1">
          <path d="M20 55H440M20 115H440M20 175H440M20 235H440" />
          <path d="M75 15V265M155 15V265M235 15V265M315 15V265M395 15V265" />
        </g>

        {/* Cluster A Halo (Road Damage - Critical) */}
        <circle cx="132" cy="108" r="56" fill="#EAF5F0" />
        <circle cx="132" cy="108" r="56" stroke="#123B35" strokeOpacity="0.2" strokeDasharray="4 4" />
        <g stroke="#123B35" strokeOpacity="0.35" strokeWidth="1.6">
          <line x1="132" y1="108" x2="96" y2="82" />
          <line x1="132" y1="108" x2="168" y2="88" />
          <line x1="132" y1="108" x2="108" y2="142" />
          <line x1="132" y1="108" x2="164" y2="136" />
        </g>
        <circle cx="96" cy="82" r="5.5" fill="#1A524A" />
        <circle cx="168" cy="88" r="5.5" fill="#1A524A" />
        <circle cx="108" cy="142" r="5.5" fill="#1A524A" />
        <circle cx="164" cy="136" r="5.5" fill="#1A524A" />
        <circle cx="132" cy="108" r="13" fill="#123B35" />
        <text x="132" y="112" textAnchor="middle" fill="#FFFFFF" fontSize="10" fontWeight="700">16</text>

        {/* Cluster B Halo (Water Leakage - High) */}
        <circle cx="315" cy="88" r="46" fill="#FCF3E1" />
        <circle cx="315" cy="88" r="46" stroke="#E8A94B" strokeOpacity="0.55" strokeDasharray="4 4" />
        <g stroke="#B87B1E" strokeOpacity="0.4" strokeWidth="1.5">
          <line x1="315" y1="88" x2="286" y2="66" />
          <line x1="315" y1="88" x2="345" y2="70" />
          <line x1="315" y1="88" x2="338" y2="116" />
        </g>
        <circle cx="286" cy="66" r="5" fill="#E8A94B" />
        <circle cx="345" cy="70" r="5" fill="#E8A94B" />
        <circle cx="338" cy="116" r="5" fill="#E8A94B" />
        <circle cx="315" cy="88" r="12" fill="#B87B1E" />
        <text x="315" y="92" textAnchor="middle" fill="#FFFFFF" fontSize="10" fontWeight="700">12</text>

        {/* Cluster C Halo (Drainage - Medium/High) */}
        <circle cx="268" cy="202" r="48" fill="#EAF5F0" />
        <circle cx="268" cy="202" r="48" stroke="#123B35" strokeOpacity="0.2" strokeDasharray="4 4" />
        <g stroke="#123B35" strokeOpacity="0.35" strokeWidth="1.5">
          <line x1="268" y1="202" x2="238" y2="185" />
          <line x1="268" y1="202" x2="300" y2="188" />
          <line x1="268" y1="202" x2="255" y2="234" />
          <line x1="268" y1="202" x2="294" y2="228" />
        </g>
        <circle cx="238" cy="185" r="5" fill="#1A524A" />
        <circle cx="300" cy="188" r="5" fill="#1A524A" />
        <circle cx="255" cy="234" r="5" fill="#1A524A" />
        <circle cx="294" cy="228" r="5" fill="#1A524A" />
        <circle cx="268" cy="202" r="12" fill="#123B35" />
        <text x="268" y="206" textAnchor="middle" fill="#FFFFFF" fontSize="10" fontWeight="700">14</text>

        {/* Geo-separation barrier callout */}
        <path d="M188 102L265 92" stroke="#B42318" strokeOpacity="0.45" strokeWidth="1.5" strokeDasharray="3 3" />
        <rect x="195" y="76" width="66" height="18" rx="9" fill="#FEF3F2" stroke="#F5C2C0" />
        <text x="228" y="88" textAnchor="middle" fill="#B42318" fontSize="8.5" fontWeight="600">Geo-Separated</text>

        {/* Labels */}
        <rect x="64" y="170" width="126" height="24" rx="6" fill="#FFFFFF" stroke="#DCE5E0" />
        <text x="127" y="185" textAnchor="middle" fill="#263746" fontSize="9.5" fontWeight="600">CL-001 · Pothole · 89% sim</text>

        <rect x="308" y="140" width="132" height="24" rx="6" fill="#FFFFFF" stroke="#DCE5E0" />
        <text x="374" y="155" textAnchor="middle" fill="#263746" fontSize="9.5" fontWeight="600">CL-002 · Pipe Leak · High</text>
      </svg>

      <div className="mt-3 grid grid-cols-3 gap-2 border-t border-surface-subtle pt-3 text-center">
        <div>
          <p className="text-[11px] font-medium text-slateink-soft">Input Scale</p>
          <p className="font-display text-sm font-bold text-forest tabular-nums">580+ reports</p>
        </div>
        <div className="border-x border-surface-subtle">
          <p className="text-[11px] font-medium text-slateink-soft">Disambiguation</p>
          <p className="font-display text-sm font-bold text-forest">Text + GPS</p>
        </div>
        <div>
          <p className="text-[11px] font-medium text-slateink-soft">Decision Model</p>
          <p className="font-display text-sm font-bold text-amberwarm-dark">Explainable AI</p>
        </div>
      </div>
    </div>
  );
}
