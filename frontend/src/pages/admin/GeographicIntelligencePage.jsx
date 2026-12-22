import React, { useCallback, useEffect, useState } from 'react';
import { MapPin, AlertCircle } from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
} from 'recharts';
import { api } from '../../services/api';
import {
  AlertBanner,
  Badge,
  Card,
  CATEGORIES,
  EmptyState,
  LoadingState,
  PageHeader,
  PRIORITY_COLORS,
} from '../../components/common/UI';
import IncidentMap from '../../components/map/IncidentMap';
import ClusterDetailDrawer from '../../components/clusters/ClusterDetailDrawer';
import { useToast } from '../../hooks/useToast';

export default function GeographicIntelligencePage() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showHotspots, setShowHotspots] = useState(true);
  const [selectedClusterId, setSelectedClusterId] = useState(null);
  const [filters, setFilters] = useState({ category: '', priority: '', area: '' });

  const loadGeo = useCallback(async (f = filters) => {
    setLoading(true);
    try {
      const res = await api.getGeoIncidents(f);
      setData(res);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  }, [filters, toast]);

  useEffect(() => {
    loadGeo(filters);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  if (loading && !data) return <LoadingState label="Loading geospatial incidents…" />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Geographic Intelligence"
        subtitle="Interactive OpenStreetMap view showing incident clusters, priority styling, and neighborhood hotspot concentration."
        badge={
          data?.is_synthetic_coords ? (
            <Badge tone="amber">Sample Synthetic Coordinates</Badge>
          ) : null
        }
      />

      {data?.missing_coords_complaints > 0 && (
        <AlertBanner type="info" title="Transparent Coordinate Handling">
          {data.missing_coords_complaints} complaint record(s) have no GPS coordinates and are
          intentionally excluded from fabricated pinning. CivicSense AI never invents coordinates
          for incidents lacking location data.
        </AlertBanner>
      )}

      {/* Map Filters */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={filters.category}
            onChange={(e) => setFilters((f) => ({ ...f, category: e.target.value }))}
            className="rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>

          <select
            value={filters.priority}
            onChange={(e) => setFilters((f) => ({ ...f, priority: e.target.value }))}
            className="rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Priorities</option>
            {['Critical', 'High', 'Medium', 'Low'].map((p) => <option key={p} value={p}>{p}</option>)}
          </select>

          <select
            value={filters.area}
            onChange={(e) => setFilters((f) => ({ ...f, area: e.target.value }))}
            className="rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-sm"
          >
            <option value="">All Areas / Wards</option>
            {(data?.available_areas || []).map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </select>

          <label className="ml-auto flex cursor-pointer items-center gap-2 rounded-lg border border-[#CEDAD4] bg-surface px-3 py-1.5 text-xs font-medium text-slateink">
            <input
              type="checkbox"
              checked={showHotspots}
              onChange={(e) => setShowHotspots(e.target.checked)}
              className="accent-forest"
            />
            Show hotspot density rings
          </label>
        </div>
      </Card>

      {!data?.has_run ? (
        <EmptyState
          icon={MapPin}
          title="No clustered coordinates yet"
          description="Run semantic clustering from the Overview page to visualize incident locations."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-8 space-y-3">
            <IncidentMap
              center={data.center}
              markers={data.markers}
              showHotspots={showHotspots}
              onSelectCluster={(id) => setSelectedClusterId(id)}
              height="520px"
            />
            <div className="flex flex-wrap items-center gap-4 px-1 text-xs text-slateink-muted">
              <span className="font-semibold text-forest">Priority Legend:</span>
              {Object.entries(PRIORITY_COLORS).map(([label, hex]) => (
                <span key={label} className="inline-flex items-center gap-1.5">
                  <span className="h-3 w-3 rounded-full" style={{ backgroundColor: hex }} />
                  {label}
                </span>
              ))}
              <span className="ml-auto tabular-nums">
                Showing <strong>{data.markers.length}</strong> plotted cluster(s)
              </span>
            </div>
          </div>

          {/* Area Concentration Panel */}
          <div className="lg:col-span-4 space-y-4">
            <Card className="p-4">
              <h3 className="font-display text-sm font-bold text-forest">
                Area-Wise Incident Concentration
              </h3>
              <p className="text-xs text-slateink-soft">
                Neighborhoods experiencing repeated complaints
              </p>
              <div className="mt-3 h-48 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={(data.area_summary || []).slice(0, 7)}
                    layout="vertical"
                    margin={{ left: 10 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 10, fill: '#526576' }} />
                    <YAxis dataKey="area" type="category" width={92} tick={{ fontSize: 10, fill: '#263746' }} />
                    <Tooltip contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }} />
                    <Bar dataKey="complaints" fill="#123B35" radius={[0, 5, 5, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="overflow-hidden">
              <div className="border-b border-[#DCE5E0] px-4 py-3">
                <h3 className="font-display text-xs font-bold uppercase tracking-wider text-forest">
                  Ward Breakdown
                </h3>
              </div>
              <div className="max-h-64 overflow-y-auto divide-y divide-[#EAEFED]">
                {(data.area_summary || []).map((a) => (
                  <button
                    key={a.area}
                    type="button"
                    onClick={() =>
                      setFilters((f) => ({ ...f, area: f.area === a.area ? '' : a.area }))
                    }
                    className={`flex w-full items-center justify-between px-4 py-2.5 text-left text-xs transition-colors hover:bg-mint/45 ${
                      filters.area === a.area ? 'bg-mint' : ''
                    }`}
                  >
                    <div>
                      <p className="font-semibold text-forest">{a.area}</p>
                      <p className="text-[11px] text-slateink-soft">{a.top_category}</p>
                    </div>
                    <div className="text-right tabular-nums">
                      <p className="font-bold text-forest">{a.complaints} reports</p>
                      <p className="text-[11px] text-slateink-muted">
                        {a.incidents} clusters · {a.high_priority} high+
                      </p>
                    </div>
                  </button>
                ))}
              </div>
            </Card>

            {data.missing_coords_clusters > 0 && (
              <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amberwarm-soft p-3 text-xs text-[#7A5110]">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{data.missing_coords_clusters} cluster(s) had no GPS coordinates and were skipped from map pins.</span>
              </div>
            )}
          </div>
        </div>
      )}

      <ClusterDetailDrawer
        clusterId={selectedClusterId}
        onClose={() => setSelectedClusterId(null)}
      />
    </div>
  );
}
