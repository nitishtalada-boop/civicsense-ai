import React, { useEffect, useState } from 'react';
import { Flame, Download, Save, RotateCcw, Info } from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
} from 'recharts';
import { api } from '../../services/api';
import {
  AlertBanner,
  Button,
  Card,
  LoadingState,
  PageHeader,
  PriorityBadge,
} from '../../components/common/UI';
import ClusterDetailDrawer from '../../components/clusters/ClusterDetailDrawer';
import { useToast } from '../../hooks/useToast';

export default function PriorityIntelligencePage() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [selectedClusterId, setSelectedClusterId] = useState(null);
  const [weights, setWeights] = useState({
    frequency_weight: 0.4,
    urgency_weight: 0.35,
    geographic_impact_weight: 0.25,
  });

  const load = async () => {
    setLoading(true);
    try {
      const res = await api.getPriorityClusters();
      setData(res);
      if (res.config) {
        setWeights({
          frequency_weight: res.config.frequency_weight,
          urgency_weight: res.config.urgency_weight,
          geographic_impact_weight: res.config.geographic_impact_weight,
        });
      }
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const sum =
    Number(weights.frequency_weight) +
    Number(weights.urgency_weight) +
    Number(weights.geographic_impact_weight);
  const validSum = Math.abs(sum - 1.0) <= 0.015;

  const handleSave = async () => {
    if (!validSum) {
      toast.error('Weights must add up to 100% (1.00).');
      return;
    }
    setSaving(true);
    try {
      const cfg = data.config;
      await api.updatePriorityConfig({
        ...weights,
        critical_min: cfg.critical_min,
        high_min: cfg.high_min,
        medium_min: cfg.medium_min,
        geo_enabled: cfg.geo_enabled,
        geo_same_radius_m: cfg.geo_same_radius_m,
        geo_max_radius_m: cfg.geo_max_radius_m,
      });
      toast.success('Priority weights updated and all clusters re-scored!');
      await load();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Loading priority intelligence…" />;

  const items = data?.items || [];
  const topChart = items.slice(0, 10).map((c) => ({
    code: c.code,
    Frequency: Number((c.frequency_score * weights.frequency_weight).toFixed(1)),
    Urgency: Number((c.urgency_score * weights.urgency_weight).toFixed(1)),
    GeoImpact: Number((c.geo_impact_score * weights.geographic_impact_weight).toFixed(1)),
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Priority Intelligence"
        subtitle="Transparent, configurable multi-factor scoring combining complaint frequency, urgency, and geographic impact."
        actions={
          items.length > 0 && (
            <a
              href={api.exportPriorityUrl()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-xs font-medium text-slateink hover:bg-surface-subtle"
            >
              <Download className="h-3.5 w-3.5" /> Export Priority CSV
            </a>
          )
        }
      />

      <AlertBanner type="info" title="Decision-Support Notice">
        Priority Score = <strong>({weights.frequency_weight.toFixed(2)} × Frequency)</strong> +{' '}
        <strong>({weights.urgency_weight.toFixed(2)} × Urgency)</strong> +{' '}
        <strong>({weights.geographic_impact_weight.toFixed(2)} × Geographic Impact)</strong>.
        Scores are normalized to 0–100 and serve strictly as transparent decision-support
        recommendations—never automatic final administrative orders.
      </AlertBanner>

      {/* Weight Configuration Card */}
      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 font-display text-base font-bold text-forest">
            <Flame className="h-4 w-4 text-amberwarm-dark" /> Configurable Formula Weights
          </h2>
          <span
            className={`rounded-full px-3 py-0.5 text-xs font-bold tabular-nums ${
              validSum ? 'bg-mint text-forest' : 'bg-red-100 text-red-800'
            }`}
          >
            Total: {(sum * 100).toFixed(0)}% {validSum ? '✓' : '(must equal 100%)'}
          </span>
        </div>

        <div className="mt-4 grid gap-5 md:grid-cols-3">
          {[
            { key: 'frequency_weight', label: 'Complaint Frequency', color: 'text-forest' },
            { key: 'urgency_weight', label: 'Urgency / Severity', color: 'text-amberwarm-dark' },
            { key: 'geographic_impact_weight', label: 'Geographic Impact', color: 'text-forest-muted' },
          ].map(({ key, label, color }) => (
            <div key={key} className="rounded-xl border border-[#DCE5E0] bg-surface p-4">
              <div className="flex items-center justify-between text-xs font-semibold">
                <span className="text-slateink">{label}</span>
                <span className={`font-display text-base font-bold tabular-nums ${color}`}>
                  {Math.round(weights[key] * 100)}%
                </span>
              </div>
              <input
                type="range"
                min="0"
                max="1"
                step="0.05"
                value={weights[key]}
                onChange={(e) => setWeights((w) => ({ ...w, [key]: Number(e.target.value) }))}
                className="cs-slider mt-3 w-full"
              />
            </div>
          ))}
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <Button onClick={handleSave} loading={saving} disabled={!validSum}>
            <Save className="h-4 w-4" /> Save &amp; Re-score Clusters
          </Button>
          <Button
            variant="outline"
            onClick={() =>
              setWeights({
                frequency_weight: 0.4,
                urgency_weight: 0.35,
                geographic_impact_weight: 0.25,
              })
            }
          >
            <RotateCcw className="h-4 w-4" /> Restore Default (40/35/25)
          </Button>
        </div>
      </Card>

      {/* Stacked Contribution Chart */}
      {topChart.length > 0 && (
        <Card className="p-5">
          <h3 className="font-display text-sm font-bold text-forest">
            Top 10 Incidents — Weighted Score Contribution
          </h3>
          <p className="text-xs text-slateink-soft">
            Shows exact points contributed by frequency, urgency, and geographic footprint
          </p>
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" vertical={false} />
                <XAxis dataKey="code" tick={{ fontSize: 11, fill: '#263746' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#526576' }} width={32} />
                <Tooltip contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Frequency" stackId="a" fill="#123B35" />
                <Bar dataKey="Urgency" stackId="a" fill="#E8A94B" />
                <Bar dataKey="GeoImpact" name="Geographic Impact" stackId="a" fill="#2A6B60" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}

      {/* Full Priority Ranking Table */}
      <Card className="overflow-hidden">
        <div className="border-b border-[#DCE5E0] px-5 py-4">
          <h3 className="font-display text-sm font-bold text-forest">
            All Ranked Incident Clusters ({items.length})
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-surface-subtle text-xs font-semibold text-slateink-muted">
              <tr>
                <th className="px-4 py-3">Cluster</th>
                <th className="px-3 py-3 text-right">Freq</th>
                <th className="px-3 py-3 text-right">Urgency</th>
                <th className="px-3 py-3 text-right">Geo</th>
                <th className="px-3 py-3 text-right">Score</th>
                <th className="px-3 py-3">Band</th>
                <th className="px-4 py-3">Rationale</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#EAEFED]">
              {items.slice(0, 40).map((c) => (
                <tr
                  key={c.cluster_id}
                  onClick={() => setSelectedClusterId(c.cluster_id)}
                  className="cursor-pointer hover:bg-mint/40"
                >
                  <td className="px-4 py-3 max-w-[230px]">
                    <span className="font-mono text-xs font-bold text-forest">{c.code}</span>
                    <p className="truncate text-xs font-medium text-slateink">{c.title}</p>
                    <p className="text-[11px] text-slateink-soft">{c.complaint_count} reports · {c.primary_category}</p>
                  </td>
                  <td className="px-3 py-3 text-right text-xs tabular-nums">{Number(c.frequency_score).toFixed(1)}</td>
                  <td className="px-3 py-3 text-right text-xs tabular-nums">{Number(c.urgency_score).toFixed(1)}</td>
                  <td className="px-3 py-3 text-right text-xs tabular-nums">{Number(c.geo_impact_score).toFixed(1)}</td>
                  <td className="px-3 py-3 text-right font-display font-bold text-forest tabular-nums">
                    {Number(c.priority_score).toFixed(1)}
                  </td>
                  <td className="px-3 py-3">
                    <PriorityBadge level={c.priority_level} />
                  </td>
                  <td className="px-4 py-3 max-w-xs text-[11px] text-slateink-muted leading-relaxed">
                    <span className="inline-flex items-start gap-1">
                      <Info className="mt-0.5 h-3 w-3 shrink-0 text-forest" />
                      {c.priority_reason}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <ClusterDetailDrawer
        clusterId={selectedClusterId}
        onClose={() => setSelectedClusterId(null)}
      />
    </div>
  );
}
