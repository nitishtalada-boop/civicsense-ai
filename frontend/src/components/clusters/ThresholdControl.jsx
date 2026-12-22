import React, { useEffect, useState } from 'react';
import { SlidersHorizontal, ArrowRight, RefreshCw, MapPin } from 'lucide-react';
import { Badge, Button, Card } from '../common/UI';

const PRESETS = [
  { value: 0.6, label: '0.60', desc: 'Inclusive' },
  { value: 0.75, label: '0.75', desc: 'Balanced' },
  { value: 0.9, label: '0.90', desc: 'Strict' },
];

function DeltaPill({ label, diff, invertGood = false }) {
  if (diff === 0 || diff === undefined || diff === null) {
    return (
      <span className="inline-flex items-center gap-1 rounded-md bg-surface-subtle px-2 py-0.5 text-xs text-slateink-muted tabular-nums">
        {label}: <strong>0</strong>
      </span>
    );
  }
  const positive = diff > 0;
  const color = invertGood
    ? positive
      ? 'bg-amberwarm-soft text-amberwarm-dark'
      : 'bg-mint text-forest'
    : positive
    ? 'bg-mint text-forest'
    : 'bg-amberwarm-soft text-amberwarm-dark';
  return (
    <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium tabular-nums ${color}`}>
      {label}: <strong>{positive ? `+${diff}` : diff}</strong>
    </span>
  );
}

export default function ThresholdControl({
  threshold,
  geoEnabled = true,
  running = false,
  comparison = null,
  onApply,
  compact = false,
}) {
  const [draft, setDraft] = useState(threshold ?? 0.75);
  const [draftGeo, setDraftGeo] = useState(geoEnabled);

  useEffect(() => {
    if (threshold !== undefined && threshold !== null) {
      setDraft(Number(threshold));
    }
  }, [threshold]);

  useEffect(() => {
    setDraftGeo(Boolean(geoEnabled));
  }, [geoEnabled]);

  const dirty =
    Math.abs(draft - (threshold ?? 0.75)) >= 0.005 || draftGeo !== Boolean(geoEnabled);

  const modeLabel =
    draft <= 0.65
      ? 'More inclusive matching (wider groups)'
      : draft >= 0.85
      ? 'Strict matching (tighter, higher purity)'
      : 'Balanced semantic grouping';

  return (
    <Card className={`border-mint-border bg-gradient-to-br from-white to-[#F4FAF7] ${compact ? 'p-4' : 'p-5'}`}>
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-forest text-white">
              <SlidersHorizontal className="h-3.5 w-3.5" />
            </div>
            <h2 className="font-display text-sm font-bold text-forest sm:text-base">
              Interactive Semantic Similarity Threshold
            </h2>
            <Badge tone="mint" className="tabular-nums">
              {draft.toFixed(2)}
            </Badge>
            <span className="text-xs text-slateink-muted">{modeLabel}</span>
          </div>

          <div className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-center">
            <input
              type="range"
              min="0.45"
              max="0.95"
              step="0.01"
              value={draft}
              onChange={(e) => setDraft(Number(e.target.value))}
              aria-label="Semantic similarity threshold"
              className="cs-slider w-full flex-1"
            />
            <div className="flex shrink-0 items-center gap-1.5">
              {PRESETS.map((p) => {
                const active = Math.abs(draft - p.value) < 0.01;
                return (
                  <button
                    key={p.label}
                    type="button"
                    onClick={() => {
                      setDraft(p.value);
                      onApply(p.value, draftGeo);
                    }}
                    disabled={running}
                    className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                      active
                        ? 'border-forest bg-forest text-white'
                        : 'border-[#CEDAD4] bg-white text-slateink hover:bg-mint hover:text-forest'
                    }`}
                  >
                    <span className="tabular-nums font-semibold">{p.label}</span>
                    <span className="ml-1 hidden opacity-80 sm:inline">{p.desc}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 lg:border-l lg:border-mint-border lg:pl-5">
          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-xs font-medium text-slateink">
            <input
              type="checkbox"
              checked={draftGeo}
              onChange={(e) => setDraftGeo(e.target.checked)}
              className="h-3.5 w-3.5 accent-forest"
            />
            <MapPin className="h-3.5 w-3.5 text-forest" />
            Geo-gating
          </label>
          <Button
            onClick={() => onApply(draft, draftGeo)}
            loading={running}
            variant={dirty ? 'primary' : 'secondary'}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${running ? 'hidden' : ''}`} />
            {running ? 'Re-clustering…' : dirty ? 'Apply & Re-cluster' : 'Re-run Clustering'}
          </Button>
        </div>
      </div>

      {comparison && (
        <div className="mt-4 flex flex-col gap-2 border-t border-mint-border/70 pt-3 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between">
          <div className="flex flex-wrap items-center gap-2 text-xs text-slateink-muted">
            <span className="font-semibold text-forest">Threshold Change Impact:</span>
            <span className="tabular-nums">
              {Number(comparison.previous_run.threshold).toFixed(2)} ({comparison.previous_run.cluster_count} clusters)
            </span>
            <ArrowRight className="h-3.5 w-3.5 text-forest" />
            <span className="font-semibold text-forest tabular-nums">
              {Number(comparison.current_run.threshold).toFixed(2)} ({comparison.current_run.cluster_count} clusters)
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            <DeltaPill label="Clusters" diff={comparison.deltas.cluster_count} />
            <DeltaPill label="Singletons" diff={comparison.deltas.singleton_count} invertGood />
            <DeltaPill label="Dup Pairs" diff={comparison.deltas.duplicate_pair_count} />
            <DeltaPill label="Regrouped" diff={comparison.deltas.complaints_regrouped} />
          </div>
        </div>
      )}
    </Card>
  );
}
