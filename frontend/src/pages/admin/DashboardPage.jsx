import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  Layers,
  GitCompareArrows,
  Flame,
  BarChart2,
  Play,
  Download,
  Printer,
  ArrowRight,
  RotateCcw,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';
import { api } from '../../services/api';
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  CATEGORIES,
  EmptyState,
  LoadingState,
  PageHeader,
  PRIORITY_COLORS,
  PriorityBadge,
  StatCard,
} from '../../components/common/UI';
import ThresholdControl from '../../components/clusters/ThresholdControl';
import ClusterDetailDrawer from '../../components/clusters/ClusterDetailDrawer';
import { useToast } from '../../hooks/useToast';

export default function DashboardPage() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [clustering, setClustering] = useState(false);
  const [modelError, setModelError] = useState(null);
  const [selectedClusterId, setSelectedClusterId] = useState(null);

  const [filters, setFilters] = useState({
    category: '',
    priority: '',
    start_date: '',
    end_date: '',
  });

  const loadSummary = useCallback(async (f = filters) => {
    setLoading(true);
    try {
      const res = await api.getDashboardSummary(f);
      setData(res);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  }, [filters, toast]);

  useEffect(() => {
    loadSummary(filters);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  const handleRunClustering = async (threshold = 0.75, geoEnabled = true) => {
    setClustering(true);
    setModelError(null);
    try {
      const res = await api.runClustering({ threshold, geo_enabled: geoEnabled });
      toast.success(
        `Clustered ${res.total_complaints} complaints into ${res.cluster_count} incidents (t=${Number(res.threshold).toFixed(2)}, ${res.duration_ms} ms).`
      );
      await loadSummary(filters);
    } catch (err) {
      if (err.status === 503 || err.code === 'MODEL_UNAVAILABLE') {
        setModelError({ message: err.message, hint: err.setupHint });
      }
      toast.error(err.message);
    } finally {
      setClustering(false);
    }
  };

  if (loading && !data) return <LoadingState label="Loading CivicSense AI overview…" />;

  const kpis = data?.kpis || {};
  const charts = data?.charts || {};
  const run = data?.run;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Executive Overview"
        subtitle="Real-time complaint clustering intelligence, recurring incident trends, and transparent priority recommendations."
        badge={
          data?.dataset?.is_synthetic ? (
            <Badge tone="amber">Synthetic Demo Dataset</Badge>
          ) : null
        }
        actions={
          <div className="no-print flex flex-wrap gap-2">
            {run && (
              <>
                <a
                  href={api.exportClustersUrl()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-xs font-medium text-slateink hover:bg-surface-subtle"
                >
                  <Download className="h-3.5 w-3.5" /> Export CSV
                </a>
                <Button variant="outline" size="sm" onClick={() => window.print()}>
                  <Printer className="h-3.5 w-3.5" /> Print PDF
                </Button>
              </>
            )}
          </div>
        }
      />

      {modelError && (
        <AlertBanner
          type="danger"
          title="Semantic Embedding Model Unavailable (all-MiniLM-L6-v2)"
        >
          <p>{modelError.message}</p>
          {modelError.hint && (
            <p className="mt-1 text-xs opacity-90">Setup tip: {modelError.hint}</p>
          )}
        </AlertBanner>
      )}

      {!data?.has_run ? (
        <EmptyState
          icon={Play}
          title="Ready to Run Real AI Semantic Clustering"
          description={
            data?.dataset
              ? `${data.dataset.record_count} complaints are loaded in SQLite. Click below to encode all descriptions with all-MiniLM-L6-v2, detect geo-aware duplicates, and build incident clusters.`
              : 'Load the 580-row demonstration dataset in Dataset Management, then run clustering.'
          }
          action={
            <div className="flex flex-wrap justify-center gap-3">
              <Button
                size="lg"
                loading={clustering}
                onClick={() => handleRunClustering(0.75, true)}
              >
                <Play className="h-4 w-4" /> Run Semantic Clustering (t = 0.75)
              </Button>
              <Link
                to="/admin/datasets"
                className="inline-flex items-center rounded-lg border border-[#CEDAD4] bg-white px-4 py-2.5 text-sm font-medium text-forest hover:bg-mint"
              >
                Manage Dataset
              </Link>
            </div>
          }
        />
      ) : (
        <>
          {/* Mandatory Interactive Similarity Threshold Control */}
          <ThresholdControl
            threshold={run.threshold}
            geoEnabled={run.geo_enabled}
            running={clustering}
            comparison={data.comparison}
            onApply={(t, geo) => handleRunClustering(t, geo)}
          />

          {/* Filters */}
          <Card className="no-print p-4">
            <div className="flex flex-wrap items-end gap-3">
              <div className="min-w-[160px] flex-1">
                <label className="mb-1 block text-[11px] font-semibold text-slateink-soft">
                  Category
                </label>
                <select
                  value={filters.category}
                  onChange={(e) => setFilters((p) => ({ ...p, category: e.target.value }))}
                  className="w-full rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm focus:border-forest focus:outline-none"
                >
                  <option value="">All Categories</option>
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div className="min-w-[140px] flex-1">
                <label className="mb-1 block text-[11px] font-semibold text-slateink-soft">
                  Priority Band
                </label>
                <select
                  value={filters.priority}
                  onChange={(e) => setFilters((p) => ({ ...p, priority: e.target.value }))}
                  className="w-full rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm focus:border-forest focus:outline-none"
                >
                  <option value="">All Priorities</option>
                  {['Critical', 'High', 'Medium', 'Low'].map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </div>
              <div className="min-w-[145px]">
                <label className="mb-1 block text-[11px] font-semibold text-slateink-soft">
                  From Date
                </label>
                <input
                  type="date"
                  value={filters.start_date}
                  onChange={(e) => setFilters((p) => ({ ...p, start_date: e.target.value }))}
                  className="w-full rounded-lg border border-[#CEDAD4] px-3 py-1.5 text-sm focus:border-forest focus:outline-none"
                />
              </div>
              <div className="min-w-[145px]">
                <label className="mb-1 block text-[11px] font-semibold text-slateink-soft">
                  To Date
                </label>
                <input
                  type="date"
                  value={filters.end_date}
                  onChange={(e) => setFilters((p) => ({ ...p, end_date: e.target.value }))}
                  className="w-full rounded-lg border border-[#CEDAD4] px-3 py-1.5 text-sm focus:border-forest focus:outline-none"
                />
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  setFilters({ category: '', priority: '', start_date: '', end_date: '' })
                }
              >
                <RotateCcw className="h-3.5 w-3.5" /> Reset
              </Button>
            </div>
          </Card>

          {/* 5 Mandatory KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <StatCard
              label="Total Complaints"
              value={kpis.total_complaints ?? 0}
              subtext={data.dataset?.is_synthetic ? 'Includes demo records' : 'Processed records'}
              icon={FileText}
            />
            <StatCard
              label="Incident Clusters"
              value={kpis.identified_clusters ?? 0}
              subtext={`${kpis.multi_complaint_clusters ?? 0} multi-report groups`}
              icon={Layers}
            />
            <StatCard
              label="Duplicate Candidates"
              value={kpis.duplicate_candidates ?? 0}
              subtext={`Threshold ≥ ${Number(run.threshold).toFixed(2)}`}
              icon={GitCompareArrows}
              accent="amber"
            />
            <StatCard
              label="High-Priority Incidents"
              value={kpis.high_priority_incidents ?? 0}
              subtext="Critical + High bands"
              icon={Flame}
              accent="danger"
            />
            <StatCard
              label="Avg per Cluster"
              value={kpis.avg_complaints_per_cluster ?? 0}
              subtext={`Run #${run.id} · ${run.duration_ms} ms`}
              icon={BarChart2}
            />
          </div>

          {/* Charts Grid */}
          <div className="grid gap-5 lg:grid-cols-12">
            {/* Complaints by Category */}
            <Card className="p-5 lg:col-span-7">
              <h3 className="font-display text-sm font-bold text-forest">
                Complaints by Category
              </h3>
              <p className="text-xs text-slateink-soft">Distribution of filtered citizen reports</p>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.by_category || []} layout="vertical" margin={{ left: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 11, fill: '#526576' }} />
                    <YAxis
                      dataKey="name"
                      type="category"
                      width={130}
                      tick={{ fontSize: 11, fill: '#263746' }}
                    />
                    <Tooltip
                      contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }}
                    />
                    <Bar dataKey="complaints" fill="#123B35" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Clusters by Priority */}
            <Card className="p-5 lg:col-span-5">
              <h3 className="font-display text-sm font-bold text-forest">
                Incident Clusters by Priority
              </h3>
              <p className="text-xs text-slateink-soft">0.40 Freq · 0.35 Urgency · 0.25 Geo</p>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={(charts.by_priority || []).filter((p) => p.value > 0)}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={56}
                      outerRadius={88}
                      paddingAngle={3}
                    >
                      {(charts.by_priority || [])
                        .filter((p) => p.value > 0)
                        .map((entry) => (
                          <Cell
                            key={entry.name}
                            fill={PRIORITY_COLORS[entry.name] || '#123B35'}
                          />
                        ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }}
                    />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Temporal Trends */}
            <Card className="p-5 lg:col-span-12">
              <h3 className="font-display text-sm font-bold text-forest">
                Daily Complaint Trends
              </h3>
              <p className="text-xs text-slateink-soft">
                Temporal spikes reveal active civic incidents and emerging hotspots
              </p>
              <div className="mt-4 h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={charts.trends || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" />
                    <XAxis
                      dataKey="date"
                      tick={{ fontSize: 10, fill: '#526576' }}
                      minTickGap={24}
                    />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#526576' }} width={32} />
                    <Tooltip
                      contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }}
                    />
                    <Area
                      type="monotone"
                      dataKey="complaints"
                      stroke="#123B35"
                      strokeWidth={2}
                      fill="#EAF5F0"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Top Affected Areas */}
            <Card className="p-5 lg:col-span-7">
              <h3 className="font-display text-sm font-bold text-forest">
                Top Affected Areas
              </h3>
              <p className="text-xs text-slateink-soft">Highest complaint volume by neighborhood / ward</p>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.top_areas || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" vertical={false} />
                    <XAxis
                      dataKey="area"
                      tick={{ fontSize: 10, fill: '#263746' }}
                      angle={-25}
                      textAnchor="end"
                      height={54}
                    />
                    <YAxis tick={{ fontSize: 11, fill: '#526576' }} width={30} />
                    <Tooltip
                      contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }}
                    />
                    <Bar dataKey="complaints" fill="#2A6B60" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Cluster-Size Distribution */}
            <Card className="p-5 lg:col-span-5">
              <h3 className="font-display text-sm font-bold text-forest">
                Cluster-Size Distribution
              </h3>
              <p className="text-xs text-slateink-soft">Singletons vs. recurring multi-report groups</p>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={charts.size_distribution || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" vertical={false} />
                    <XAxis dataKey="bucket" tick={{ fontSize: 10, fill: '#263746' }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#526576' }} width={30} />
                    <Tooltip
                      contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }}
                    />
                    <Bar dataKey="clusters" fill="#E8A94B" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          {/* Top Priority Incidents table */}
          <Card className="overflow-hidden">
            <div className="flex items-center justify-between border-b border-[#DCE5E0] px-5 py-4">
              <div>
                <h3 className="font-display text-sm font-bold text-forest">
                  Highest-Priority Incident Clusters
                </h3>
                <p className="text-xs text-slateink-soft">
                  Click any row to inspect supporting complaints and AI grouping rationale
                </p>
              </div>
              <Link
                to="/admin/clusters"
                className="inline-flex items-center gap-1 text-xs font-semibold text-forest hover:underline"
              >
                View all clusters <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-surface-subtle text-xs font-semibold text-slateink-muted">
                  <tr>
                    <th className="px-5 py-3">Cluster</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-4 py-3">Location</th>
                    <th className="px-4 py-3 text-right">Reports</th>
                    <th className="px-5 py-3 text-right">Priority</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EAEFED]">
                  {(data.top_incidents || []).map((c) => (
                    <tr
                      key={c.cluster_id}
                      onClick={() => setSelectedClusterId(c.cluster_id)}
                      className="cursor-pointer transition-colors hover:bg-mint/40"
                    >
                      <td className="px-5 py-3">
                        <span className="font-mono text-xs font-bold text-forest">{c.code}</span>
                        <p className="max-w-md truncate text-sm font-medium text-slateink">
                          {c.title}
                        </p>
                      </td>
                      <td className="px-4 py-3 text-xs text-slateink-muted whitespace-nowrap">
                        {c.primary_category}
                      </td>
                      <td className="px-4 py-3 text-xs text-slateink-muted max-w-[200px] truncate">
                        {c.primary_location}
                      </td>
                      <td className="px-4 py-3 text-right font-display font-bold text-forest tabular-nums">
                        {c.complaint_count}
                      </td>
                      <td className="px-5 py-3 text-right">
                        <PriorityBadge level={c.priority_level} score={c.priority_score} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}

      <ClusterDetailDrawer
        clusterId={selectedClusterId}
        onClose={() => setSelectedClusterId(null)}
      />
    </div>
  );
}
