import React, { useCallback, useEffect, useState } from 'react';
import {
  Database, Upload, Download, RefreshCw, Search, CheckCircle2, Sparkles,
} from 'lucide-react';
import { api } from '../../services/api';
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  CATEGORIES,
  LoadingState,
  PageHeader,
  Pagination,
} from '../../components/common/UI';
import { useToast } from '../../hooks/useToast';

export default function DatasetManagementPage() {
  const toast = useToast();
  const [datasets, setDatasets] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [seeding, setSeeding] = useState(false);
  const [embedding, setEmbedding] = useState(false);

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('');

  const loadDatasets = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listDatasets();
      const list = res.datasets || [];
      setDatasets(list);
      const active = list.find((d) => d.is_active) || list[0];
      if (active) setActiveId(active.id);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  }, [toast]);

  const loadPreview = useCallback(async (id, p = 1, q = search, cat = category) => {
    if (!id) return;
    try {
      const res = await api.previewDataset(id, {
        page: p,
        page_size: 15,
        search: q,
        category: cat,
      });
      setPreview(res);
    } catch (err) {
      toast.error(err.message);
    }
  }, [search, category, toast]);

  useEffect(() => {
    loadDatasets();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (activeId) loadPreview(activeId, page, search, category);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeId, page, category]);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const res = await api.uploadCsv(file);
      toast.success(`Imported ${res.dataset.processed_count} validated records from ${file.name}.`);
      setPage(1);
      await loadDatasets();
      setActiveId(res.dataset.id);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleSeedDemo = async () => {
    setSeeding(true);
    try {
      const res = await api.seedSynthetic(true);
      toast.success(`Generated and loaded ${res.dataset.processed_count} synthetic demo records.`);
      setPage(1);
      await loadDatasets();
      setActiveId(res.dataset.id);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSeeding(false);
    }
  };

  const handleEmbed = async () => {
    setEmbedding(true);
    try {
      const res = await api.embedDataset();
      toast.success(`Embedded ${res.newly_encoded} new record(s) (${res.total_complaints} total ready).`);
      await loadDatasets();
      if (activeId) await loadPreview(activeId, page, search, category);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setEmbedding(false);
    }
  };

  const activeDs = datasets.find((d) => d.id === activeId);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dataset Management"
        subtitle="Upload municipal CSV complaint files, inspect validation & missing-value summaries, or regenerate the 580-record demonstration dataset."
        actions={
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" loading={seeding} onClick={handleSeedDemo}>
              <RefreshCw className="h-4 w-4" /> Seed 580 Demo CSV
            </Button>
            <Button loading={embedding} onClick={handleEmbed}>
              <Sparkles className="h-4 w-4" /> Generate Embeddings
            </Button>
          </div>
        }
      />

      {/* Upload & Dataset Cards */}
      <div className="grid gap-5 lg:grid-cols-12">
        <Card className="p-5 lg:col-span-5">
          <h2 className="flex items-center gap-2 font-display text-base font-bold text-forest">
            <Upload className="h-4 w-4" /> Import Complaint CSV
          </h2>
          <p className="mt-1 text-xs text-slateink-muted">
            Required columns: <code className="rounded bg-surface-subtle px-1">complaint_title</code>,{' '}
            <code className="rounded bg-surface-subtle px-1">complaint_description</code>,{' '}
            <code className="rounded bg-surface-subtle px-1">category</code>,{' '}
            <code className="rounded bg-surface-subtle px-1">location</code>. Optional: GPS coords, date, urgency, ground-truth ID.
          </p>
          <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-mint-border bg-surface px-4 py-8 text-center transition-colors hover:border-forest/40 hover:bg-mint/40">
            <Upload className="h-7 w-7 text-forest" />
            <p className="mt-2 text-sm font-semibold text-forest">
              {uploading ? 'Validating and importing CSV…' : 'Click to upload .csv file'}
            </p>
            <p className="mt-0.5 text-xs text-slateink-soft">Supports 500–5,000+ rows</p>
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={handleUpload}
              disabled={uploading}
              className="sr-only"
            />
          </label>
        </Card>

        <Card className="p-5 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-display text-base font-bold text-forest">
              <Database className="h-4 w-4" /> Stored Datasets
            </h2>
            {activeDs && (
              <a
                href={api.datasetExportUrl(activeDs.id)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#CEDAD4] bg-white px-3 py-1.5 text-xs font-medium text-slateink hover:bg-surface-subtle"
              >
                <Download className="h-3.5 w-3.5" /> Download CSV
              </a>
            )}
          </div>

          {loading ? (
            <div className="mt-4"><LoadingState label="Loading datasets…" /></div>
          ) : (
            <div className="mt-4 space-y-2.5 max-h-56 overflow-y-auto">
              {datasets.map((d) => (
                <div
                  key={d.id}
                  onClick={() => {
                    setActiveId(d.id);
                    setPage(1);
                  }}
                  className={`cursor-pointer rounded-xl border p-3.5 transition-colors ${
                    d.id === activeId
                      ? 'border-forest bg-mint/40'
                      : 'border-[#DCE5E0] bg-white hover:bg-surface'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-bold text-forest">{d.name}</p>
                      {d.is_synthetic && <Badge tone="amber">Synthetic Demo</Badge>}
                      {d.is_active && (
                        <Badge tone="mint">
                          <CheckCircle2 className="h-3 w-3" /> Active
                        </Badge>
                      )}
                    </div>
                    {!d.is_active && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={async (e) => {
                          e.stopPropagation();
                          await api.activateDataset(d.id);
                          await loadDatasets();
                          toast.success('Switched active dataset.');
                        }}
                      >
                        Set Active
                      </Button>
                    )}
                  </div>
                  <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-slateink-muted tabular-nums">
                    <span>Processed: <strong className="text-forest">{d.processed_count}</strong> / {d.record_count}</span>
                    <span>Embedded: <strong className="text-forest">{d.embedded_count}</strong></span>
                    <span>Labeled (GT): <strong className="text-forest">{d.labeled_count}</strong></span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Validation Warnings & Missing-Value Summary */}
      {activeDs && (activeDs.validation_warnings?.length > 0 || Object.keys(activeDs.missing_summary || {}).length > 0) && (
        <AlertBanner type="warning" title="Data Validation & Missing-Value Report">
          <div className="space-y-1.5 text-xs">
            {activeDs.validation_warnings?.map((w, i) => <p key={i}>• {w}</p>)}
            {Object.keys(activeDs.missing_summary || {}).length > 0 && (
              <p className="pt-1">
                <strong>Missing counts by column:</strong>{' '}
                {Object.entries(activeDs.missing_summary)
                  .map(([col, cnt]) => `${col} (${cnt})`)
                  .join(', ')}
              </p>
            )}
          </div>
        </AlertBanner>
      )}

      {/* Record Preview Table */}
      {preview && (
        <Card className="overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#DCE5E0] px-5 py-4">
            <div>
              <h3 className="font-display text-sm font-bold text-forest">
                Dataset Preview ({preview.total} records)
              </h3>
              <p className="text-xs text-slateink-soft">
                Inspecting original descriptions, preprocessed status, and embedding readiness
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  setPage(1);
                  loadPreview(activeId, 1, search, category);
                }}
                className="flex gap-2"
              >
                <div className="relative">
                  <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slateink-soft" />
                  <input
                    type="text"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search records…"
                    className="rounded-lg border border-[#CEDAD4] py-1.5 pl-8 pr-3 text-xs focus:border-forest focus:outline-none"
                  />
                </div>
                <Button size="sm" variant="secondary" type="submit">Go</Button>
              </form>
              <select
                value={category}
                onChange={(e) => {
                  setCategory(e.target.value);
                  setPage(1);
                }}
                className="rounded-lg border border-[#CEDAD4] bg-white px-2.5 py-1.5 text-xs"
              >
                <option value="">All Categories</option>
                {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-surface-subtle font-semibold text-slateink-muted">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-3 py-3">Title &amp; Description</th>
                  <th className="px-3 py-3">Category</th>
                  <th className="px-3 py-3">Location / GPS</th>
                  <th className="px-3 py-3">Date</th>
                  <th className="px-3 py-3">Urgency</th>
                  <th className="px-3 py-3">Embedded</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#EAEFED]">
                {preview.items.map((r) => (
                  <tr key={r.complaint_id} className="hover:bg-surface">
                    <td className="px-4 py-3 font-mono font-semibold text-forest whitespace-nowrap">
                      {r.complaint_id}
                    </td>
                    <td className="px-3 py-3 max-w-sm">
                      <p className="font-semibold text-slateink">{r.title}</p>
                      <p className="line-clamp-1 text-slateink-muted">{r.description}</p>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap">{r.category}</td>
                    <td className="px-3 py-3 max-w-[180px]">
                      <p className="truncate font-medium text-slateink">{r.location}</p>
                      <p className="text-[10px] text-slateink-soft tabular-nums">
                        {r.latitude !== null && r.longitude !== null
                          ? `${Number(r.latitude).toFixed(4)}, ${Number(r.longitude).toFixed(4)}`
                          : 'NULL (no GPS)'}
                      </p>
                    </td>
                    <td className="px-3 py-3 whitespace-nowrap tabular-nums">{r.submitted_date}</td>
                    <td className="px-3 py-3 whitespace-nowrap">{r.urgency}</td>
                    <td className="px-3 py-3 whitespace-nowrap">
                      <Badge tone={r.is_embedded ? 'mint' : 'neutral'}>
                        {r.is_embedded ? 'Yes' : 'Pending'}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="px-5 pb-4">
            <Pagination
              page={page}
              pageSize={15}
              total={preview.total}
              onPageChange={setPage}
            />
          </div>
        </Card>
      )}
    </div>
  );
}
