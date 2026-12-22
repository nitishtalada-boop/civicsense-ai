import React, { useEffect, useState } from 'react';
import { Cpu, MapPin, Save, RefreshCw } from 'lucide-react';
import { api } from '../../services/api';
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  LoadingState,
  PageHeader,
} from '../../components/common/UI';
import { useToast } from '../../hooks/useToast';

export default function SettingsPage() {
  const toast = useToast();
  const [model, setModel] = useState(null);
  const [config, setConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [warming, setWarming] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [m, c] = await Promise.all([api.modelStatus(), api.getPriorityConfig()]);
      setModel(m);
      setConfig(c);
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

  const handleWarm = async () => {
    setWarming(true);
    try {
      const m = await api.warmModel();
      setModel(m);
      toast.success('Semantic model loaded and ready!');
    } catch (err) {
      toast.error(err.message);
      try {
        setModel(await api.modelStatus());
      } catch {
        // ignore
      }
    } finally {
      setWarming(false);
    }
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.updatePriorityConfig({
        frequency_weight: Number(config.frequency_weight),
        urgency_weight: Number(config.urgency_weight),
        geographic_impact_weight: Number(config.geographic_impact_weight),
        critical_min: Number(config.critical_min),
        high_min: Number(config.high_min),
        medium_min: Number(config.medium_min),
        geo_enabled: Boolean(config.geo_enabled),
        geo_same_radius_m: Number(config.geo_same_radius_m),
        geo_max_radius_m: Number(config.geo_max_radius_m),
      });
      toast.success('Settings saved and active cluster priorities updated.');
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState label="Loading settings…" />;

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        title="System Settings"
        subtitle="Configure geographic disambiguation parameters, priority band cutoffs, and inspect SentenceTransformers model readiness."
      />

      {/* Model Readiness */}
      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="rounded-lg bg-forest p-2 text-white">
              <Cpu className="h-4 w-4" />
            </div>
            <div>
              <h2 className="font-display text-base font-bold text-forest">
                Semantic Embedding Model
              </h2>
              <p className="text-xs text-slateink-soft">{model?.model_name}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone={model?.ready ? 'mint' : 'amber'}>
              {model?.ready ? 'Ready' : model?.status || 'Unknown'}
            </Badge>
            <Button size="sm" variant="secondary" loading={warming} onClick={handleWarm}>
              <RefreshCw className="h-3.5 w-3.5" /> Load / Test Model
            </Button>
          </div>
        </div>

        {!model?.ready && (
          <AlertBanner type="warning" title="Model Setup Note">
            <p className="text-xs">{model?.error || 'Model is not loaded yet.'}</p>
            {model?.setup_hint && <p className="mt-1 text-xs">{model.setup_hint}</p>}
          </AlertBanner>
        )}

        <p className="text-xs text-slateink-muted">
          Honest failure policy: if <code className="rounded bg-surface-subtle px-1">all-MiniLM-L6-v2</code>{' '}
          cannot be loaded, CivicSense AI surfaces HTTP 503 with setup instructions rather than
          silently generating random similarity scores.
        </p>
      </Card>

      {/* Geo & Priority Band Settings */}
      {config && (
        <form onSubmit={handleSave} className="space-y-5">
          <Card className="p-5 space-y-4">
            <div className="flex items-center gap-2">
              <MapPin className="h-4 w-4 text-forest" />
              <h2 className="font-display text-base font-bold text-forest">
                Geographic Disambiguation Gate
              </h2>
            </div>

            <label className="flex cursor-pointer items-center gap-2.5 text-sm font-medium text-slateink">
              <input
                type="checkbox"
                checked={Boolean(config.geo_enabled)}
                onChange={(e) => setConfig({ ...config, geo_enabled: e.target.checked })}
                className="h-4 w-4 accent-forest"
              />
              Enable GPS Haversine distance gating during duplicate detection &amp; clustering
            </label>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold text-slateink">
                  Same-Incident Radius (meters)
                </label>
                <input
                  type="number"
                  min="50"
                  max="5000"
                  value={config.geo_same_radius_m}
                  onChange={(e) => setConfig({ ...config, geo_same_radius_m: e.target.value })}
                  className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm tabular-nums"
                />
                <p className="mt-1 text-[11px] text-slateink-soft">
                  Reports within this distance keep 100% of their semantic similarity score.
                </p>
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-slateink">
                  Max Merge Separation Radius (meters)
                </label>
                <input
                  type="number"
                  min="100"
                  max="20000"
                  value={config.geo_max_radius_m}
                  onChange={(e) => setConfig({ ...config, geo_max_radius_m: e.target.value })}
                  className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm tabular-nums"
                />
                <p className="mt-1 text-[11px] text-slateink-soft">
                  Pairs farther apart than this are forced separate even with identical wording.
                </p>
              </div>
            </div>
          </Card>

          <Card className="p-5 space-y-4">
            <h2 className="font-display text-base font-bold text-forest">
              Priority Classification Band Thresholds (0–100)
            </h2>
            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#B42318]">
                  Critical Minimum
                </label>
                <input
                  type="number"
                  min="50"
                  max="99"
                  value={config.critical_min}
                  onChange={(e) => setConfig({ ...config, critical_min: e.target.value })}
                  className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#B45309]">
                  High Minimum
                </label>
                <input
                  type="number"
                  min="25"
                  max="90"
                  value={config.high_min}
                  onChange={(e) => setConfig({ ...config, high_min: e.target.value })}
                  className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm tabular-nums"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-forest">
                  Medium Minimum
                </label>
                <input
                  type="number"
                  min="10"
                  max="75"
                  value={config.medium_min}
                  onChange={(e) => setConfig({ ...config, medium_min: e.target.value })}
                  className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm tabular-nums"
                />
              </div>
            </div>
          </Card>

          <Button type="submit" loading={saving}>
            <Save className="h-4 w-4" /> Save Configuration
          </Button>
        </form>
      )}
    </div>
  );
}
