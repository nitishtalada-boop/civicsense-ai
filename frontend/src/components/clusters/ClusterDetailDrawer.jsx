import React, { useEffect, useState } from 'react';
import {
  X, MapPin, Calendar, Layers, Sparkles, Info, CheckCircle2, AlertCircle,
} from 'lucide-react';
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid,
} from 'recharts';
import { api } from '../../services/api';
import { Badge, LoadingState, PriorityBadge } from '../common/UI';

function FactorBar({ label, value, color = '#123B35' }) {
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-xs">
        <span className="font-medium text-slateink-muted">{label}</span>
        <span className="font-semibold text-forest tabular-nums">{Number(value).toFixed(1)} / 100</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-surface-subtle">
        <div
          className="h-full rounded-full transition-all duration-300"
          style={{ width: `${Math.min(100, Math.max(2, Number(value)))}%`, backgroundColor: color }}
        />
      </div>
    </div>
  );
}

export default function ClusterDetailDrawer({ clusterId, onClose }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!clusterId) return;
    let active = true;
    setLoading(true);
    setError('');
    api
      .getClusterDetail(clusterId)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [clusterId]);

  if (!clusterId) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-[#0C2A25]/35 backdrop-blur-[1px]">
      <div
        className="fixed inset-0"
        onClick={onClose}
        aria-hidden="true"
      />
      <aside
        role="dialog"
        aria-modal="true"
        aria-label="Incident cluster details"
        className="relative z-10 flex h-full w-full max-w-2xl flex-col bg-surface shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4 border-b border-[#DCE5E0] bg-white px-6 py-4">
          <div className="min-w-0">
            {data ? (
              <>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-forest px-2 py-0.5 text-xs font-bold text-white tabular-nums">
                    {data.code}
                  </span>
                  <PriorityBadge level={data.priority_level} score={data.priority_score} />
                  <Badge tone="mint">{data.primary_category}</Badge>
                </div>
                <h2 className="mt-2 font-display text-lg font-bold leading-snug text-forest">
                  {data.title}
                </h2>
              </>
            ) : (
              <h2 className="font-display text-lg font-bold text-forest">Cluster Details</h2>
            )}
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slateink-muted hover:bg-surface-subtle hover:text-forest"
            aria-label="Close detail panel"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {loading && <LoadingState label="Loading supporting complaints…" />}
          {error && (
            <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
              <AlertCircle className="h-4 w-4 shrink-0" /> {error}
            </div>
          )}

          {data && !loading && (
            <>
              {/* Quick metadata strip */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-[#DCE5E0] bg-white p-3">
                  <p className="text-[11px] text-slateink-soft">Reports</p>
                  <p className="mt-0.5 font-display text-xl font-bold text-forest tabular-nums">
                    {data.complaint_count}
                  </p>
                </div>
                <div className="rounded-xl border border-[#DCE5E0] bg-white p-3">
                  <p className="text-[11px] text-slateink-soft">Avg Similarity</p>
                  <p className="mt-0.5 font-display text-xl font-bold text-forest tabular-nums">
                    {(Number(data.avg_similarity) * 100).toFixed(1)}%
                  </p>
                </div>
                <div className="rounded-xl border border-[#DCE5E0] bg-white p-3 col-span-2">
                  <p className="flex items-center gap-1 text-[11px] text-slateink-soft">
                    <MapPin className="h-3 w-3" /> Primary Location
                  </p>
                  <p className="mt-0.5 truncate text-sm font-semibold text-forest">
                    {data.primary_location}
                  </p>
                  <p className="mt-0.5 flex items-center gap-1 text-[11px] text-slateink-soft tabular-nums">
                    <Calendar className="h-3 w-3" /> {data.min_date} to {data.max_date}
                  </p>
                </div>
              </div>

              {/* Explainable AI insight */}
              <div className="rounded-xl border border-mint-border bg-white p-4">
                <div className="flex items-center gap-2 text-sm font-bold text-forest">
                  <Sparkles className="h-4 w-4 text-amberwarm-dark" />
                  Why These Complaints Were Grouped
                </div>
                <p className="mt-1.5 text-sm leading-relaxed text-slateink-muted">
                  {data.explainability?.grouping_reason || data.summary}
                </p>
                {data.explainability?.top_keywords?.length > 0 && (
                  <div className="mt-3 flex flex-wrap items-center gap-1.5">
                    <span className="text-xs font-medium text-slateink-soft">Key concepts:</span>
                    {data.explainability.top_keywords.map((kw) => (
                      <Badge key={kw} tone="mint">{kw}</Badge>
                    ))}
                  </div>
                )}
              </div>

              {/* Priority breakdown */}
              <div className="rounded-xl border border-[#DCE5E0] bg-white p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="flex items-center gap-2 text-sm font-bold text-forest">
                    <Layers className="h-4 w-4" /> Priority Score Breakdown
                  </h3>
                  <span className="font-display text-base font-bold text-forest tabular-nums">
                    {Number(data.priority_score).toFixed(1)} / 100
                  </span>
                </div>
                <div className="space-y-2.5">
                  <FactorBar label="Complaint Frequency" value={data.frequency_score} color="#123B35" />
                  <FactorBar label="Urgency / Severity" value={data.urgency_score} color="#E8A94B" />
                  <FactorBar label="Geographic Impact" value={data.geo_impact_score} color="#2A6B60" />
                </div>
                <p className="flex items-start gap-1.5 rounded-lg bg-surface-subtle p-2.5 text-xs text-slateink-muted">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-forest" />
                  <span>
                    {data.priority_reason} <em>Decision-support recommendation only.</em>
                  </span>
                </p>
              </div>

              {/* Temporal evolution */}
              {data.evolution?.length > 1 && (
                <div className="rounded-xl border border-[#DCE5E0] bg-white p-4">
                  <h3 className="mb-3 text-sm font-bold text-forest">
                    Cluster Evolution Over Time
                  </h3>
                  <div className="h-40 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={data.evolution}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" />
                        <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#526576' }} />
                        <YAxis allowDecimals={false} tick={{ fontSize: 10, fill: '#526576' }} width={28} />
                        <Tooltip
                          contentStyle={{
                            borderRadius: 8,
                            border: '1px solid #DCE5E0',
                            fontSize: 12,
                          }}
                        />
                        <Area
                          type="monotone"
                          dataKey="cumulative_reports"
                          name="Cumulative Reports"
                          stroke="#123B35"
                          fill="#EAF5F0"
                          strokeWidth={2}
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}

              {/* All supporting complaints */}
              <div>
                <h3 className="mb-3 text-sm font-bold text-forest">
                  Supporting Citizen Complaints ({data.members?.length || 0})
                </h3>
                <div className="space-y-2.5">
                  {(data.members || []).map((m) => {
                    const isRep = m.complaint_id === data.representative_complaint_id;
                    return (
                      <div
                        key={m.complaint_id}
                        className={`rounded-xl border p-3.5 ${
                          isRep
                            ? 'border-forest/40 bg-[#F4FAF7]'
                            : 'border-[#DCE5E0] bg-white'
                        }`}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <span className="font-mono text-[11px] font-semibold text-forest">
                              {m.complaint_id}
                            </span>
                            {isRep && (
                              <Badge tone="mint">
                                <CheckCircle2 className="h-3 w-3" /> Representative
                              </Badge>
                            )}
                            <Badge tone={m.source === 'citizen_portal' ? 'amber' : 'neutral'}>
                              {m.source === 'citizen_portal' ? 'Citizen Portal' : 'Demo CSV'}
                            </Badge>
                          </div>
                          <span className="text-[11px] font-semibold text-forest tabular-nums">
                            {(Number(m.similarity_to_medoid) * 100).toFixed(1)}% match
                          </span>
                        </div>
                        <p className="mt-1.5 text-sm font-semibold text-slateink">{m.title}</p>
                        <p className="mt-1 text-xs leading-relaxed text-slateink-muted">
                          {m.description}
                        </p>
                        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slateink-soft">
                          <span>{m.location}</span>
                          <span>{m.submitted_date}</span>
                          <span>Urgency: <strong className="text-slateink">{m.urgency}</strong></span>
                          <span>
                            {m.latitude !== null && m.longitude !== null
                              ? `${Number(m.latitude).toFixed(4)}, ${Number(m.longitude).toFixed(4)}`
                              : 'No GPS coordinates'}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
