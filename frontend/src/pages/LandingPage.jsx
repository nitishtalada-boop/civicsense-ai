import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BrainCircuit,
  Layers,
  Scale,
  MapPin,
  FilePlus2,
  Cpu,
  FolderKanban,
  TrendingUp,
  CheckCircle2,
} from 'lucide-react';
import { SmartCityHeroVisual } from '../assets/CivicMark';

const HIGHLIGHTS = [
  {
    icon: BrainCircuit,
    title: 'Intelligent Semantic Understanding',
    desc: 'Uses all-MiniLM-L6-v2 sentence embeddings to catch paraphrased complaints, informal wording, and minor typos—never simple keyword matching.',
  },
  {
    icon: Layers,
    title: 'Automated Complaint Clustering',
    desc: 'Geo-aware Agglomerative Clustering groups reports of the same physical issue while keeping identical wording in distant wards cleanly separated.',
  },
  {
    icon: Scale,
    title: 'Transparent Incident Prioritization',
    desc: 'Normalizes frequency (40%), urgency (35%), and geographic impact (25%) with configurable weights and plain-English decision-support explanations.',
  },
  {
    icon: MapPin,
    title: 'Geographic Incident Intelligence',
    desc: 'Maps clustered civic issues on OpenStreetMap with hotspot density rings, ward concentration rankings, and honest handling of missing coordinates.',
  },
];

const STEPS = [
  {
    num: '01',
    icon: FilePlus2,
    title: 'Collect Citizen Complaints',
    desc: 'Ingest complaints through the friendly Citizen Portal or upload municipal CSV datasets with 500+ records.',
  },
  {
    num: '02',
    icon: Cpu,
    title: 'Understand Meaning with AI',
    desc: 'Normalize text and encode descriptions into 384-dimensional semantic vectors with real cosine similarity.',
  },
  {
    num: '03',
    icon: FolderKanban,
    title: 'Group Related Incidents',
    desc: 'Combine semantic similarity and GPS proximity to build clean, inspectable incident clusters.',
  },
  {
    num: '04',
    icon: TrendingUp,
    title: 'Prioritize & Support Action',
    desc: 'Surface critical hotspots, explore thresholds interactively, evaluate against ground truth, and export reports.',
  },
];

export default function LandingPage() {
  return (
    <div>
      {/* Hero */}
      <section className="border-b border-[#DCE5E0] bg-white">
        <div className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:py-20">
          <div className="lg:col-span-6">
            <span className="inline-flex items-center gap-2 rounded-full border border-mint-border bg-mint px-3 py-1 text-xs font-semibold text-forest">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Semantic AI · Geo-Aware Clustering · Transparent Priority
            </span>
            <h1 className="mt-5 font-display text-3xl font-extrabold leading-[1.12] text-forest sm:text-4xl lg:text-[2.75rem]">
              Turning Thousands of Complaints into Meaningful Action.
            </h1>
            <p className="mt-4 max-w-xl text-base leading-relaxed text-slateink-muted">
              An intelligent civic incident management platform that understands citizen
              complaints, identifies recurring problems and helps authorities prioritize
              what matters most.
            </p>
            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link
                to="/report"
                className="inline-flex items-center gap-2 rounded-lg bg-forest px-5 py-3 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-forest-light"
              >
                Get Started <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/admin"
                className="inline-flex items-center gap-2 rounded-lg border border-mint-border bg-mint px-5 py-3 text-sm font-semibold text-forest transition-colors hover:bg-mint-strong"
              >
                Explore Dashboard
              </Link>
            </div>
            <p className="mt-6 text-xs text-slateink-soft">
              Built for municipal teams, analysts &amp; hackathon evaluation. Processes 500+
              complaints with real pretrained transformers and honest ground-truth metrics.
            </p>
          </div>
          <div className="lg:col-span-6">
            <SmartCityHeroVisual />
          </div>
        </div>
      </section>

      {/* Impact highlights */}
      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="max-w-2xl">
          <p className="text-xs font-bold uppercase tracking-wider text-amberwarm-dark">
            Platform Impact
          </p>
          <h2 className="mt-1 font-display text-2xl font-bold text-forest sm:text-3xl">
            From noisy complaint queues to auditable civic decisions
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-slateink-muted">
            Every cluster, similarity score, priority ranking, and evaluation percentage
            is computed live from real data and inspectable by administrators.
          </p>
        </div>

        <div className="mt-9 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {HIGHLIGHTS.map(({ icon: Icon, title, desc }) => (
            <div
              key={title}
              className="rounded-xl border border-[#DCE5E0] bg-white p-5 shadow-card transition-shadow hover:shadow-elevated"
            >
              <div className="inline-flex rounded-lg bg-mint p-2.5 text-forest">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 font-display text-base font-bold leading-snug text-forest">
                {title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-slateink-muted">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="border-y border-[#DCE5E0] bg-mint/45">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <div className="text-center">
            <p className="text-xs font-bold uppercase tracking-wider text-amberwarm-dark">
              How It Works
            </p>
            <h2 className="mt-1 font-display text-2xl font-bold text-forest sm:text-3xl">
              Four transparent steps from report to action
            </h2>
          </div>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map(({ num, icon: Icon, title, desc }) => (
              <div
                key={num}
                className="relative rounded-xl border border-mint-border bg-white p-5 shadow-card"
              >
                <div className="flex items-center justify-between">
                  <span className="font-display text-2xl font-extrabold text-mint-strong tabular-nums">
                    {num}
                  </span>
                  <div className="rounded-lg bg-forest p-2 text-white">
                    <Icon className="h-4 w-4" />
                  </div>
                </div>
                <h3 className="mt-4 font-display text-base font-bold text-forest">{title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-slateink-muted">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="flex flex-col items-start justify-between gap-6 rounded-2xl bg-forest px-6 py-10 text-white sm:px-10 md:flex-row md:items-center">
          <div className="max-w-xl">
            <h2 className="font-display text-2xl font-bold sm:text-3xl">
              Ready to inspect live semantic clustering?
            </h2>
            <p className="mt-2 text-sm text-mint/85">
              Submit a new citizen complaint to see it indexed immediately, or open the
              Admin Console to adjust the similarity threshold across 580+ reports.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/report"
              className="rounded-lg bg-amberwarm px-5 py-2.5 text-sm font-bold text-forest-dark transition-all hover:brightness-95"
            >
              Submit Complaint
            </Link>
            <Link
              to="/admin"
              className="rounded-lg border border-white/30 px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-white/10"
            >
              Open Admin Console
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
