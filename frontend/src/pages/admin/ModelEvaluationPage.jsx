import React, { useEffect, useState } from 'react';
import { BarChart3, Play, Download, ShieldCheck, AlertTriangle } from 'lucide-react';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
} from 'recharts';
import { api } from '../../services/api';
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  EmptyState,
  LoadingState,
  PageHeader,
  StatCard,
} from '../../components/common/UI';
import { useToast } from '../../hooks/useToast';

export default function ModelEvaluationPage() {
  const toast = useToast();
  const [latest, setLatest] = useState(null);
  const [history, setHistory] = useState([]);
  const [evalMode, setEvalMode] = useState('cluster_co_membership');
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [latRes, histRes] = await Promise.all([
        api.getLatestEvaluation(),
        api.getEvaluationHistory(),
      ]);
      setLatest(latRes.has_evaluation ? latRes.evaluation : null);
      setHistory(histRes.items || []);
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

  const handleRunEval = async () => {
    setRunning(true);
    try {
      const res = await api.runEvaluation({ eval_mode: evalMode });
      setLatest(res);
      toast.success(
        `Evaluation complete: F1 ${(res.f1_score * 100).toFixed(1)}%, Purity ${(res.cluster_purity * 100).toFixed(1)}%.`
      );
      const histRes = await api.getEvaluationHistory();
      setHistory(histRes.items || []);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setRunning(false);
    }
  };

  if (loading) return <LoadingState label="Loading evaluation records…" />;

  const chartData = [...history]
    .reverse()
    .map((h) => ({
      run: `t=${Number(h.threshold).toFixed(2)}`,
      Precision: Number((h.precision * 100).toFixed(1)),
      Recall: Number((h.recall * 100).toFixed(1)),
      F1: Number((h.f1_score * 100).toFixed(1)),
      Purity: Number((h.cluster_purity * 100).toFixed(1)),
    }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Model Evaluation"
        subtitle="Honest ground-truth benchmarking of duplicate detection and clustering quality—strictly isolated from inference to prevent data leakage."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {latest && (
              <a
                href={api.exportEvaluationUrl()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-xs font-medium text-slateink hover:bg-surface-subtle"
              >
                <Download className="h-3.5 w-3.5" /> Export CSV
              </a>
            )}
            <Button onClick={handleRunEval} loading={running}>
              <Play className="h-4 w-4" /> Run Evaluation
            </Button>
          </div>
        }
      />

      {/* Mode Selector + Leakage Guarantee */}
      <Card className="p-5">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="flex items-center gap-1.5 text-sm font-bold text-forest">
              <ShieldCheck className="h-4 w-4 text-forest" /> Strict Ground-Truth Isolation
            </p>
            <p className="mt-0.5 text-xs text-slateink-muted">
              <code className="rounded bg-surface-subtle px-1 py-0.5 font-mono">ground_truth_incident_id</code>{' '}
              is never passed into preprocessing, embedding, similarity, clustering, or priority scoring.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {[
              { id: 'cluster_co_membership', label: 'Cluster Co-Membership' },
              { id: 'pairwise_threshold', label: 'Pairwise Threshold Cutoff' },
            ].map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => setEvalMode(m.id)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                  evalMode === m.id
                    ? 'border-forest bg-forest text-white'
                    : 'border-[#CEDAD4] bg-white text-slateink hover:bg-mint'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>
      </Card>

      {!latest ? (
        <EmptyState
          icon={BarChart3}
          title="Evaluation has not been run yet"
          description="CivicSense AI never displays fabricated accuracy scores. Ensure clustering has executed on a labeled dataset, then click Run Evaluation above to compute actual Precision, Recall, F1, Purity, and the confusion matrix."
          action={
            <Button size="lg" loading={running} onClick={handleRunEval}>
              <Play className="h-4 w-4" /> Compute Real Metrics Now
            </Button>
          }
        />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="Precision"
              value={`${(latest.precision * 100).toFixed(1)}%`}
              subtext="TP / (TP + FP)"
            />
            <StatCard
              label="Recall"
              value={`${(latest.recall * 100).toFixed(1)}%`}
              subtext="TP / (TP + FN)"
            />
            <StatCard
              label="F1-Score"
              value={`${(latest.f1_score * 100).toFixed(1)}%`}
              subtext="Harmonic mean of P & R"
              accent="amber"
            />
            <StatCard
              label="Cluster Purity"
              value={`${(latest.cluster_purity * 100).toFixed(1)}%`}
              subtext={`Threshold ${Number(latest.threshold).toFixed(2)}`}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            {/* Confusion Matrix */}
            <Card className="p-5 lg:col-span-6">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="font-display text-base font-bold text-forest">
                    Pairwise Confusion Matrix
                  </h3>
                  <p className="text-xs text-slateink-soft tabular-nums">
                    Evaluated across all {latest.total_pairs.toLocaleString()} unordered pairs ({latest.labeled_count} labeled complaints)
                  </p>
                </div>
                <Badge tone="mint">
                  {latest.eval_mode === 'cluster_co_membership' ? 'Co-Cluster' : 'Pairwise'}
                </Badge>
              </div>

              <div className="mt-5 grid grid-cols-3 gap-2 text-center text-xs">
                <div />
                <div className="font-semibold text-slateink-muted pb-1">Predicted Same</div>
                <div className="font-semibold text-slateink-muted pb-1">Predicted Different</div>

                <div className="flex items-center justify-end pr-2 font-semibold text-slateink-muted">
                  Actual Same
                </div>
                <div className="rounded-xl border border-mint-border bg-mint p-4">
                  <p className="text-[11px] font-semibold text-forest">True Positive (TP)</p>
                  <p className="mt-1 font-display text-2xl font-extrabold text-forest tabular-nums">
                    {latest.tp.toLocaleString()}
                  </p>
                </div>
                <div className="rounded-xl border border-[#EDD39B] bg-amberwarm-soft p-4">
                  <p className="text-[11px] font-semibold text-[#7A5110]">False Negative (FN)</p>
                  <p className="mt-1 font-display text-2xl font-extrabold text-[#7A5110] tabular-nums">
                    {latest.fn.toLocaleString()}
                  </p>
                </div>

                <div className="flex items-center justify-end pr-2 font-semibold text-slateink-muted">
                  Actual Different
                </div>
                <div className="rounded-xl border border-[#F5C2C0] bg-[#FEF3F2] p-4">
                  <p className="text-[11px] font-semibold text-[#912018]">False Positive (FP)</p>
                  <p className="mt-1 font-display text-2xl font-extrabold text-[#912018] tabular-nums">
                    {latest.fp.toLocaleString()}
                  </p>
                </div>
                <div className="rounded-xl border border-[#DCE5E0] bg-surface p-4">
                  <p className="text-[11px] font-semibold text-slateink-muted">True Negative (TN)</p>
                  <p className="mt-1 font-display text-2xl font-extrabold text-slateink tabular-nums">
                    {latest.tn.toLocaleString()}
                  </p>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap gap-3 text-xs text-slateink-muted">
                <span>
                  Split ground-truth incidents:{' '}
                  <strong className="text-forest tabular-nums">
                    {latest.details?.split_ground_truth_incidents ?? '—'}
                  </strong>
                </span>
                <span>
                  Mixed predicted clusters:{' '}
                  <strong className="text-forest tabular-nums">
                    {latest.details?.mixed_predicted_clusters ?? '—'}
                  </strong>
                </span>
              </div>
            </Card>

            {/* Metric Definitions & Honest Limitations */}
            <Card className="p-5 lg:col-span-6 space-y-4">
              <div>
                <h3 className="font-display text-base font-bold text-forest">
                  Metric Definitions
                </h3>
                <ul className="mt-2 space-y-2 text-xs leading-relaxed text-slateink-muted">
                  {Object.entries(latest.details?.metric_definitions || {}).map(([k, v]) => (
                    <li key={k} className="rounded-lg bg-surface p-2.5">
                      <span className="font-bold capitalize text-forest">{k.replace('_', ' ')}:</span>{' '}
                      {v}
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <h3 className="flex items-center gap-1.5 font-display text-sm font-bold text-forest">
                  <AlertTriangle className="h-4 w-4 text-amberwarm-dark" /> Model Limitations
                </h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slateink-muted">
                  {(latest.details?.limitations || []).map((lim, i) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            </Card>
          </div>

          {chartData.length > 1 && (
            <Card className="p-5">
              <h3 className="font-display text-sm font-bold text-forest">
                Evaluation History Across Runs / Thresholds
              </h3>
              <p className="text-xs text-slateink-soft">
                Compare Precision, Recall, F1, and Cluster Purity across your experiments
              </p>
              <div className="mt-4 h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E6EDE9" />
                    <XAxis dataKey="run" tick={{ fontSize: 11, fill: '#263746' }} />
                    <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: '#526576' }} width={40} />
                    <Tooltip contentStyle={{ borderRadius: 8, border: '1px solid #DCE5E0', fontSize: 12 }} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <Line type="monotone" dataKey="Precision" stroke="#123B35" strokeWidth={2} />
                    <Line type="monotone" dataKey="Recall" stroke="#E8A94B" strokeWidth={2} />
                    <Line type="monotone" dataKey="F1" stroke="#2A6B60" strokeWidth={2.5} />
                    <Line type="monotone" dataKey="Purity" stroke="#64748B" strokeDasharray="4 4" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
