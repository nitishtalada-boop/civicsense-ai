import React, { useCallback, useEffect, useState } from 'react';
import { GitCompareArrows, MapPin, ShieldAlert, CheckCircle2, Search, Sparkles } from 'lucide-react';
import { api } from '../../services/api';
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  LoadingState,
  PageHeader,
  Pagination,
} from '../../components/common/UI';
import { useToast } from '../../hooks/useToast';

const DEMO_PAIRS = [
  {
    label: 'Paraphrased Same Incident',
    a: {
      title: 'Deep road crater near CMH metro',
      desc: 'Dangerous pothle on 100ft rd opp Metro pillar causing bikes to skid after rain.',
      loc: 'Indiranagar - CMH Junction',
      lat: '12.9731',
      lng: '77.6404',
    },
    b: {
      title: 'Broken tarmac endangering commuters',
      desc: 'The asphalt has completely caved in at the Indiranagar 100 Feet Road crossing. Please patch urgently.',
      loc: 'Indiranagar - 100ft Road',
      lat: '12.9734',
      lng: '77.6408',
    },
  },
  {
    label: 'Same Text, Distant Wards (Geo Block)',
    a: {
      title: 'Clean water pipeline burst flooding road',
      desc: 'A major underground drinking water pipe burst early morning and clean water is gushing across the street.',
      loc: 'Whitefield - Brookefield Signal',
      lat: '12.9698',
      lng: '77.7500',
    },
    b: {
      title: 'Clean water pipeline burst flooding road',
      desc: 'A major underground drinking water pipe burst early morning and clean water is gushing across the street.',
      loc: 'Malleshwaram - 8th Main Circle',
      lat: '13.0031',
      lng: '77.5643',
    },
  },
  {
    label: 'Different Civic Issues',
    a: {
      title: 'Streetlights dark near park gate',
      desc: 'Six LED poles beside the lake walkway stopped switching on after sunset creating safety risks.',
      loc: 'HSR Layout - Agara Lake',
      lat: '12.9101',
      lng: '77.6382',
    },
    b: {
      title: 'Rotting vegetable waste pileup',
      desc: 'Heaps of decaying produce and plastic sacks piled behind the market causing foul stench and stray dogs.',
      loc: 'Marathahalli - ORR Market',
      lat: '12.9602',
      lng: '77.6962',
    },
  },
];

export default function SemanticAnalysisPage() {
  const toast = useToast();
  const [compA, setCompA] = useState(DEMO_PAIRS[0].a);
  const [compB, setCompB] = useState(DEMO_PAIRS[0].b);
  const [threshold, setThreshold] = useState(0.75);
  const [geoEnabled, setGeoEnabled] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [result, setResult] = useState(null);

  // Stored pairs list
  const [pairsData, setPairsData] = useState({ total: 0, items: [] });
  const [loadingPairs, setLoadingPairs] = useState(false);
  const [pairFilter, setPairFilter] = useState('all'); // all | candidates | geo_blocked
  const [pairSearch, setPairSearch] = useState('');
  const [page, setPage] = useState(1);

  const fetchPairs = useCallback(async (p = page, mode = pairFilter, q = pairSearch) => {
    setLoadingPairs(true);
    try {
      const res = await api.listDuplicatePairs({
        page: p,
        page_size: 12,
        only_candidates: mode === 'candidates',
        only_geo_blocked: mode === 'geo_blocked',
        search: q,
      });
      setPairsData(res);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setLoadingPairs(false);
    }
  }, [page, pairFilter, pairSearch, toast]);

  useEffect(() => {
    fetchPairs(page, pairFilter, pairSearch);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, pairFilter]);

  const handleCompare = async (e) => {
    e?.preventDefault();
    setComparing(true);
    try {
      const res = await api.compareSemantics({
        complaint_a_title: compA.title,
        complaint_a_description: compA.desc,
        complaint_a_location: compA.loc,
        complaint_a_lat: compA.lat ? Number(compA.lat) : null,
        complaint_a_lng: compA.lng ? Number(compA.lng) : null,
        complaint_b_title: compB.title,
        complaint_b_description: compB.desc,
        complaint_b_location: compB.loc,
        complaint_b_lat: compB.lat ? Number(compB.lat) : null,
        complaint_b_lng: compB.lng ? Number(compB.lng) : null,
        threshold,
        geo_enabled: geoEnabled,
      });
      setResult(res);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Semantic Duplicate Analysis"
        subtitle="Compare any two complaints in real time using all-MiniLM-L6-v2 embeddings and inspect geo-aware candidate duplicate pairs."
      />

      {/* Live Complaint A vs B Comparator */}
      <Card className="p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <div className="rounded-lg bg-forest p-2 text-white">
              <GitCompareArrows className="h-4 w-4" />
            </div>
            <div>
              <h2 className="font-display text-base font-bold text-forest">
                Live Complaint Comparator (A vs. B)
              </h2>
              <p className="text-xs text-slateink-soft">
                Real cosine similarity on normalized MiniLM sentence embeddings — never mocked
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {DEMO_PAIRS.map((d) => (
              <button
                key={d.label}
                type="button"
                onClick={() => {
                  setCompA(d.a);
                  setCompB(d.b);
                  setResult(null);
                }}
                className="rounded-lg border border-mint-border bg-mint/60 px-2.5 py-1 text-[11px] font-semibold text-forest hover:bg-mint"
              >
                {d.label}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleCompare} className="mt-5 space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            {/* Complaint A */}
            <div className="rounded-xl border border-[#DCE5E0] bg-surface p-4 space-y-2.5">
              <span className="inline-block rounded bg-forest px-2 py-0.5 text-[10px] font-bold text-white">
                COMPLAINT A
              </span>
              <input
                type="text"
                value={compA.title}
                onChange={(e) => setCompA({ ...compA, title: e.target.value })}
                placeholder="Complaint A title"
                className="w-full rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-sm focus:border-forest focus:outline-none"
              />
              <textarea
                rows={3}
                value={compA.desc}
                onChange={(e) => setCompA({ ...compA, desc: e.target.value })}
                placeholder="Enter Complaint A description…"
                className="w-full rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-sm focus:border-forest focus:outline-none"
              />
              <div className="grid grid-cols-3 gap-2">
                <input
                  type="text"
                  value={compA.loc}
                  onChange={(e) => setCompA({ ...compA, loc: e.target.value })}
                  placeholder="Location"
                  className="col-span-1 rounded-lg border border-[#CEDAD4] bg-white px-2.5 py-1.5 text-xs focus:border-forest focus:outline-none"
                />
                <input
                  type="text"
                  value={compA.lat}
                  onChange={(e) => setCompA({ ...compA, lat: e.target.value })}
                  placeholder="Lat (opt)"
                  className="rounded-lg border border-[#CEDAD4] bg-white px-2.5 py-1.5 text-xs tabular-nums focus:border-forest focus:outline-none"
                />
                <input
                  type="text"
                  value={compA.lng}
                  onChange={(e) => setCompA({ ...compA, lng: e.target.value })}
                  placeholder="Lng (opt)"
                  className="rounded-lg border border-[#CEDAD4] bg-white px-2.5 py-1.5 text-xs tabular-nums focus:border-forest focus:outline-none"
                />
              </div>
            </div>

            {/* Complaint B */}
            <div className="rounded-xl border border-[#DCE5E0] bg-surface p-4 space-y-2.5">
              <span className="inline-block rounded bg-amberwarm px-2 py-0.5 text-[10px] font-bold text-forest-dark">
                COMPLAINT B
              </span>
              <input
                type="text"
                value={compB.title}
                onChange={(e) => setCompB({ ...compB, title: e.target.value })}
                placeholder="Complaint B title"
                className="w-full rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-sm focus:border-forest focus:outline-none"
              />
              <textarea
                rows={3}
                value={compB.desc}
                onChange={(e) => setCompB({ ...compB, desc: e.target.value })}
                placeholder="Enter Complaint B description…"
                className="w-full rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-sm focus:border-forest focus:outline-none"
              />
              <div className="grid grid-cols-3 gap-2">
                <input
                  type="text"
                  value={compB.loc}
                  onChange={(e) => setCompB({ ...compB, loc: e.target.value })}
                  placeholder="Location"
                  className="col-span-1 rounded-lg border border-[#CEDAD4] bg-white px-2.5 py-1.5 text-xs focus:border-forest focus:outline-none"
                />
                <input
                  type="text"
                  value={compB.lat}
                  onChange={(e) => setCompB({ ...compB, lat: e.target.value })}
                  placeholder="Lat (opt)"
                  className="rounded-lg border border-[#CEDAD4] bg-white px-2.5 py-1.5 text-xs tabular-nums focus:border-forest focus:outline-none"
                />
                <input
                  type="text"
                  value={compB.lng}
                  onChange={(e) => setCompB({ ...compB, lng: e.target.value })}
                  placeholder="Lng (opt)"
                  className="rounded-lg border border-[#CEDAD4] bg-white px-2.5 py-1.5 text-xs tabular-nums focus:border-forest focus:outline-none"
                />
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-4 text-xs">
              <label className="flex items-center gap-2 font-medium text-slateink">
                Threshold:
                <input
                  type="number"
                  min="0.40"
                  max="0.95"
                  step="0.05"
                  value={threshold}
                  onChange={(e) => setThreshold(Number(e.target.value))}
                  className="w-20 rounded-lg border border-[#CEDAD4] px-2 py-1 text-xs tabular-nums"
                />
              </label>
              <label className="flex cursor-pointer items-center gap-1.5 font-medium text-slateink">
                <input
                  type="checkbox"
                  checked={geoEnabled}
                  onChange={(e) => setGeoEnabled(e.target.checked)}
                  className="accent-forest"
                />
                Apply geographic disambiguation
              </label>
            </div>
            <Button type="submit" loading={comparing}>
              <Sparkles className="h-4 w-4" /> Compare Semantically
            </Button>
          </div>
        </form>

        {result && (
          <div className="mt-5 rounded-xl border border-mint-border bg-[#F4FAF7] p-5">
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="rounded-lg bg-white p-4 border border-[#DCE5E0]">
                <p className="text-[11px] font-medium text-slateink-soft">Raw Semantic Similarity</p>
                <p className="mt-1 font-display text-3xl font-extrabold text-forest tabular-nums">
                  {result.similarity_percentage}%
                </p>
                <p className="mt-1 text-[11px] text-slateink-muted">Cosine score ({result.text_similarity})</p>
              </div>
              <div className="rounded-lg bg-white p-4 border border-[#DCE5E0]">
                <p className="text-[11px] font-medium text-slateink-soft">Geo-Adjusted Score</p>
                <p className="mt-1 font-display text-3xl font-extrabold text-forest tabular-nums">
                  {result.geo_adjusted_percentage}%
                </p>
                <p className="mt-1 flex items-center gap-1 text-[11px] text-slateink-muted">
                  <MapPin className="h-3 w-3" /> {result.distance_label}
                </p>
              </div>
              <div className="rounded-lg bg-white p-4 border border-[#DCE5E0] flex flex-col justify-between">
                <p className="text-[11px] font-medium text-slateink-soft">Match Classification</p>
                <p className="mt-1 font-display text-base font-bold leading-snug text-forest">
                  {result.match_classification}
                </p>
                <div className="mt-2">
                  {result.is_duplicate_candidate ? (
                    <Badge tone="mint"><CheckCircle2 className="h-3 w-3" /> Duplicate Candidate</Badge>
                  ) : result.location_status === 'distant' && result.text_similarity >= threshold ? (
                    <Badge tone="danger"><ShieldAlert className="h-3 w-3" /> Blocked by Distance</Badge>
                  ) : (
                    <Badge tone="neutral">Separate Incidents</Badge>
                  )}
                </div>
              </div>
            </div>

            <p className="mt-4 text-sm text-slateink">{result.match_reason}</p>

            <div className="mt-3 grid gap-2 text-[11px] sm:grid-cols-2">
              <div className="rounded-lg bg-white/80 p-2.5 border border-[#DCE5E0]">
                <span className="font-bold text-forest">Preprocessed A: </span>
                <span className="text-slateink-muted">{result.preprocessed_a}</span>
              </div>
              <div className="rounded-lg bg-white/80 p-2.5 border border-[#DCE5E0]">
                <span className="font-bold text-forest">Preprocessed B: </span>
                <span className="text-slateink-muted">{result.preprocessed_b}</span>
              </div>
            </div>
          </div>
        )}
      </Card>

      {/* Dataset duplicate pairs explorer */}
      <Card className="overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-[#DCE5E0] px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-display text-base font-bold text-forest">
              Detected Pairwise Comparisons
            </h2>
            <p className="text-xs text-slateink-soft">
              Showing stored high-similarity pairs from the latest clustering run
              {pairsData.threshold ? ` (threshold ${Number(pairsData.threshold).toFixed(2)})` : ''}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {[
              { id: 'all', label: 'All High-Sim' },
              { id: 'candidates', label: 'Duplicate Candidates' },
              { id: 'geo_blocked', label: 'Geo-Blocked Twins' },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setPairFilter(tab.id);
                  setPage(1);
                }}
                className={`rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
                  pairFilter === tab.id
                    ? 'border-forest bg-forest text-white'
                    : 'border-[#CEDAD4] bg-white text-slateink hover:bg-mint'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div className="border-b border-[#EAEFED] bg-surface px-5 py-3">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setPage(1);
              fetchPairs(1, pairFilter, pairSearch);
            }}
            className="flex gap-2 max-w-md"
          >
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slateink-soft" />
              <input
                type="text"
                value={pairSearch}
                onChange={(e) => setPairSearch(e.target.value)}
                placeholder="Filter by ward, title, or ID…"
                className="w-full rounded-lg border border-[#CEDAD4] bg-white py-1.5 pl-8 pr-3 text-xs focus:border-forest focus:outline-none"
              />
            </div>
            <Button type="submit" size="sm" variant="secondary">Search</Button>
          </form>
        </div>

        <div className="p-5">
          {loadingPairs ? (
            <LoadingState label="Loading duplicate pairs…" />
          ) : pairsData.items.length === 0 ? (
            <AlertBanner type="info" title="No pairs match this filter">
              Run semantic clustering from the Overview page first, or switch filter tabs.
            </AlertBanner>
          ) : (
            <>
              <div className="space-y-3">
                {pairsData.items.map((p) => (
                  <div
                    key={p.id}
                    className="rounded-xl border border-[#DCE5E0] bg-white p-4 transition-colors hover:border-mint-strong"
                  >
                    <div className="grid gap-3 md:grid-cols-12 md:items-center">
                      <div className="md:col-span-5">
                        <span className="font-mono text-[10px] font-bold text-forest">{p.complaint_a_id}</span>
                        <p className="text-sm font-semibold text-slateink">{p.title_a}</p>
                        <p className="text-[11px] text-slateink-soft">{p.location_a}</p>
                      </div>
                      <div className="flex flex-col items-start gap-1 md:col-span-2 md:items-center md:text-center">
                        <span className="font-display text-lg font-extrabold text-forest tabular-nums">
                          {(p.text_similarity * 100).toFixed(1)}%
                        </span>
                        <span className="text-[10px] text-slateink-soft tabular-nums">
                          {p.distance_meters !== null
                            ? p.distance_meters >= 1000
                              ? `${(p.distance_meters / 1000).toFixed(2)} km apart`
                              : `${Math.round(p.distance_meters)} m apart`
                            : 'No GPS'}
                        </span>
                        {p.location_status === 'distant' && p.text_similarity >= (pairsData.threshold || 0.75) ? (
                          <Badge tone="danger">Geo-Separated</Badge>
                        ) : p.is_duplicate_candidate ? (
                          <Badge tone="mint">Candidate</Badge>
                        ) : (
                          <Badge tone="neutral">Below Cutoff</Badge>
                        )}
                      </div>
                      <div className="md:col-span-5">
                        <span className="font-mono text-[10px] font-bold text-amberwarm-dark">{p.complaint_b_id}</span>
                        <p className="text-sm font-semibold text-slateink">{p.title_b}</p>
                        <p className="text-[11px] text-slateink-soft">{p.location_b}</p>
                      </div>
                    </div>
                    <p className="mt-2.5 border-t border-surface-subtle pt-2 text-xs text-slateink-muted">
                      {p.match_reason}
                    </p>
                  </div>
                ))}
              </div>
              <Pagination
                page={page}
                pageSize={12}
                total={pairsData.total}
                onPageChange={setPage}
              />
            </>
          )}
        </div>
      </Card>
    </div>
  );
}
