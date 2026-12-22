import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Search,
  LayoutGrid,
  List,
  MapPin,
  Calendar,
  Layers,
  Download,
} from 'lucide-react';
import { api } from '../../services/api';
import {
  Badge,
  Button,
  Card,
  CATEGORIES,
  EmptyState,
  LoadingState,
  PageHeader,
  Pagination,
  PriorityBadge,
} from '../../components/common/UI';
import ThresholdControl from '../../components/clusters/ThresholdControl';
import ClusterDetailDrawer from '../../components/clusters/ClusterDetailDrawer';
import { useToast } from '../../hooks/useToast';

export default function ClusterExplorerPage() {
  const toast = useToast();
  const [searchParams] = useSearchParams();
  const [viewMode, setViewMode] = useState('cards');
  const [data, setData] = useState({ run: null, total: 0, items: [], comparison: null });
  const [loading, setLoading] = useState(true);
  const [clustering, setClustering] = useState(false);
  const [selectedClusterId, setSelectedClusterId] = useState(null);

  const [query, setQuery] = useState({
    search: searchParams.get('q') || '',
    category: '',
    priority: '',
    min_count: 1,
    sort_by: 'priority_score',
    sort_dir: 'desc',
    page: 1,
  });

  const loadClusters = useCallback(async (q = query) => {
    setLoading(true);
    try {
      const res = await api.listClusters({ ...q, page_size: 12 });
      setData(res);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  }, [query, toast]);

  useEffect(() => {
    loadClusters(query);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query.category, query.priority, query.min_count, query.sort_by, query.sort_dir, query.page]);

  const handleThresholdApply = async (threshold, geoEnabled) => {
    setClustering(true);
    try {
      const res = await api.runClustering({ threshold, geo_enabled: geoEnabled });
      toast.success(`Updated to ${res.cluster_count} clusters at threshold ${Number(res.threshold).toFixed(2)}.`);
      setQuery((q) => ({ ...q, page: 1 }));
      await loadClusters({ ...query, page: 1 });
    } catch (err) {
      toast.error(err.message);
    } finally {
      setClustering(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Incident Cluster Explorer"
        subtitle="Inspect every generated incident cluster, adjust the similarity threshold live, and drill into supporting citizen descriptions."
        actions={
          data.run && (
            <a
              href={api.exportClustersUrl()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-xs font-medium text-slateink hover:bg-surface-subtle"
            >
              <Download className="h-3.5 w-3.5" /> Export Clusters CSV
            </a>
          )
        }
      />

      {data.run && (
        <ThresholdControl
          compact
          threshold={data.run.threshold}
          geoEnabled={data.run.geo_enabled}
          running={clustering}
          comparison={data.comparison}
          onApply={handleThresholdApply}
        />
      )}

      {/* Toolbar */}
      <Card className="p-4">
        <div className="flex flex-wrap items-end gap-3">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setQuery((q) => ({ ...q, page: 1 }));
              loadClusters({ ...query, page: 1 });
            }}
            className="flex flex-1 min-w-[220px] gap-2"
          >
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slateink-soft" />
              <input
                type="text"
                value={query.search}
                onChange={(e) => setQuery((q) => ({ ...q, search: e.target.value }))}
                placeholder="Search title, code, location…"
                className="w-full rounded-lg border border-[#CEDAD4] py-1.5 pl-9 pr-3 text-sm focus:border-forest focus:outline-none"
              />
            </div>
            <Button type="submit" size="sm" variant="secondary">Go</Button>
          </form>

          <select
            value={query.category}
            onChange={(e) => setQuery((q) => ({ ...q, category: e.target.value, page: 1 }))}
            aria-label="Filter by category"
            className="rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>

          <select
            value={query.priority}
            onChange={(e) => setQuery((q) => ({ ...q, priority: e.target.value, page: 1 }))}
            aria-label="Filter by priority"
            className="rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Priorities</option>
            {['Critical', 'High', 'Medium', 'Low'].map((p) => <option key={p} value={p}>{p}</option>)}
          </select>

          <select
            value={query.min_count}
            onChange={(e) => setQuery((q) => ({ ...q, min_count: Number(e.target.value), page: 1 }))}
            aria-label="Filter by minimum cluster size"
            className="rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm"
          >
            <option value={1}>All Sizes (incl. singletons)</option>
            <option value={2}>Recurring only (2+)</option>
            <option value={5}>Major (5+)</option>
            <option value={10}>Hotspots (10+)</option>
          </select>

          <select
            value={query.sort_by}
            onChange={(e) => setQuery((q) => ({ ...q, sort_by: e.target.value, page: 1 }))}
            aria-label="Sort clusters"
            className="rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm"
          >
            <option value="priority_score">Sort: Priority</option>
            <option value="complaint_count">Sort: Complaint Count</option>
            <option value="avg_similarity">Sort: Similarity</option>
            <option value="max_date">Sort: Most Recent</option>
          </select>

          <div className="flex overflow-hidden rounded-lg border border-[#CEDAD4] bg-white">
            <button
              type="button"
              onClick={() => setViewMode('cards')}
              className={`p-2 ${viewMode === 'cards' ? 'bg-forest text-white' : 'text-slateink-muted hover:bg-surface-subtle'}`}
              aria-label="Card view"
            >
              <LayoutGrid className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setViewMode('table')}
              className={`p-2 ${viewMode === 'table' ? 'bg-forest text-white' : 'text-slateink-muted hover:bg-surface-subtle'}`}
              aria-label="Table view"
            >
              <List className="h-4 w-4" />
            </button>
          </div>
        </div>
      </Card>

      {loading ? (
        <LoadingState label="Fetching incident clusters…" />
      ) : data.items.length === 0 ? (
        <EmptyState
          icon={Layers}
          title="No clusters found"
          description="Either clustering has not run yet or no clusters match your active filters."
        />
      ) : viewMode === 'cards' ? (
        <>
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {data.items.map((c) => (
              <Card
                key={c.cluster_id}
                className="flex cursor-pointer flex-col p-5 transition-all hover:border-forest/40 hover:shadow-elevated"
              >
                <button
                  type="button"
                  onClick={() => setSelectedClusterId(c.cluster_id)}
                  className="flex h-full flex-col text-left"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="rounded bg-forest px-2 py-0.5 font-mono text-[11px] font-bold text-white">
                      {c.code}
                    </span>
                    <PriorityBadge level={c.priority_level} score={c.priority_score} />
                  </div>
                  <h3 className="mt-3 font-display text-base font-bold leading-snug text-forest">
                    {c.title}
                  </h3>
                  <p className="mt-1.5 line-clamp-2 flex-1 text-xs leading-relaxed text-slateink-muted">
                    {c.summary}
                  </p>
                  <div className="mt-4 space-y-1.5 border-t border-surface-subtle pt-3 text-xs text-slateink-muted">
                    <p className="flex items-center gap-1.5 truncate">
                      <MapPin className="h-3.5 w-3.5 shrink-0 text-forest" /> {c.primary_location}
                    </p>
                    <p className="flex items-center gap-1.5 tabular-nums">
                      <Calendar className="h-3.5 w-3.5 shrink-0 text-slateink-soft" />
                      {c.min_date} to {c.max_date}
                    </p>
                  </div>
                  <div className="mt-3 flex items-center justify-between">
                    <Badge tone="mint">{c.primary_category}</Badge>
                    <span className="text-xs font-bold text-forest tabular-nums">
                      {c.complaint_count} report{c.complaint_count === 1 ? '' : 's'} ·{' '}
                      {(c.avg_similarity * 100).toFixed(0)}% sim
                    </span>
                  </div>
                </button>
              </Card>
            ))}
          </div>
          <Pagination
            page={query.page}
            pageSize={12}
            total={data.total}
            onPageChange={(p) => setQuery((q) => ({ ...q, page: p }))}
          />
        </>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-surface-subtle text-xs font-semibold text-slateink-muted">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Incident Title</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Location</th>
                  <th className="px-4 py-3">Date Range</th>
                  <th className="px-4 py-3 text-right">Count</th>
                  <th className="px-4 py-3 text-right">Priority</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAEFED]">
                {data.items.map((c) => (
                  <tr
                    key={c.cluster_id}
                    onClick={() => setSelectedClusterId(c.cluster_id)}
                    className="cursor-pointer hover:bg-mint/40"
                  >
                    <td className="px-4 py-3 font-mono text-xs font-bold text-forest whitespace-nowrap">
                      {c.code}
                    </td>
                    <td className="px-4 py-3 max-w-xs font-medium text-slateink">{c.title}</td>
                    <td className="px-4 py-3 text-xs text-slateink-muted whitespace-nowrap">
                      {c.primary_category}
                    </td>
                    <td className="px-4 py-3 text-xs text-slateink-muted max-w-[180px] truncate">
                      {c.primary_location}
                    </td>
                    <td className="px-4 py-3 text-xs text-slateink-soft whitespace-nowrap tabular-nums">
                      {c.min_date} – {c.max_date}
                    </td>
                    <td className="px-4 py-3 text-right font-display font-bold text-forest tabular-nums">
                      {c.complaint_count}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <PriorityBadge level={c.priority_level} score={c.priority_score} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="px-5 pb-4">
            <Pagination
              page={query.page}
              pageSize={12}
              total={data.total}
              onPageChange={(p) => setQuery((q) => ({ ...q, page: p }))}
            />
          </div>
        </Card>
      )}

      <ClusterDetailDrawer
        clusterId={selectedClusterId}
        onClose={() => setSelectedClusterId(null)}
      />
    </div>
  );
}
