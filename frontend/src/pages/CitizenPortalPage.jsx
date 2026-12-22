import React, { useState } from 'react';
import {
  CheckCircle2,
  Search,
  Upload,
  MapPin,
  FileText,
  Sparkles,
  AlertCircle,
  Copy,
} from 'lucide-react';
import { api, resolveAssetUrl } from '../services/api';
import {
  AlertBanner,
  Badge,
  Button,
  Card,
  CATEGORIES,
  PriorityBadge,
  URGENCY_LEVELS,
} from '../components/common/UI';
import { useToast } from '../hooks/useToast';

const INITIAL_FORM = {
  citizen_name: '',
  title: '',
  description: '',
  category: 'Road damage',
  location: '',
  landmark: '',
  submitted_date: new Date().toISOString().slice(0, 10),
  urgency: 'Medium',
  latitude: '',
  longitude: '',
  image_path: '',
};

export default function CitizenPortalPage() {
  const toast = useToast();
  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [confirmation, setConfirmation] = useState(null);
  const [matchResult, setMatchResult] = useState(null);
  const [matching, setMatching] = useState(false);

  // Lookup state
  const [lookupId, setLookupId] = useState('');
  const [lookupLoading, setLookupLoading] = useState(false);
  const [lookupData, setLookupData] = useState(null);
  const [lookupError, setLookupError] = useState('');

  const update = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) setErrors((prev) => ({ ...prev, [field]: '' }));
  };

  const validate = () => {
    const e = {};
    if (form.title.trim().length < 4) e.title = 'Enter a short title (at least 4 characters).';
    if (form.description.trim().length < 10)
      e.description = 'Describe the issue clearly (at least 10 characters).';
    if (form.location.trim().length < 2) e.location = 'Area or locality is required.';
    if (form.latitude && (isNaN(Number(form.latitude)) || Math.abs(Number(form.latitude)) > 90))
      e.latitude = 'Valid latitude is between -90 and 90.';
    if (form.longitude && (isNaN(Number(form.longitude)) || Math.abs(Number(form.longitude)) > 180))
      e.longitude = 'Valid longitude is between -180 and 180.';
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const res = await api.uploadImage(file);
      update('image_path', res.image_path);
      toast.success('Photo attached successfully.');
    } catch (err) {
      toast.error(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    setMatchResult(null);
    try {
      const payload = {
        citizen_name: form.citizen_name.trim() || null,
        title: form.title.trim(),
        description: form.description.trim(),
        category: form.category,
        location: form.location.trim(),
        landmark: form.landmark.trim() || null,
        submitted_date: form.submitted_date,
        urgency: form.urgency,
        latitude: form.latitude ? Number(form.latitude) : null,
        longitude: form.longitude ? Number(form.longitude) : null,
        image_path: form.image_path || null,
      };
      const res = await api.submitComplaint(payload);
      setConfirmation(res);
      setLookupId(res.complaint_id);
      setForm({ ...INITIAL_FORM, submitted_date: new Date().toISOString().slice(0, 10) });
      toast.success(`Complaint submitted! ID: ${res.complaint_id}`);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCheckMatches = async (id) => {
    setMatching(true);
    try {
      const res = await api.matchComplaint(id);
      setMatchResult(res);
    } catch (err) {
      toast.error(err.message);
    } finally {
      setMatching(false);
    }
  };

  const handleLookup = async (e) => {
    e.preventDefault();
    if (!lookupId.trim()) return;
    setLookupLoading(true);
    setLookupError('');
    setLookupData(null);
    try {
      const res = await api.getComplaint(lookupId.trim());
      setLookupData(res);
    } catch (err) {
      setLookupError(err.message);
    } finally {
      setLookupLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="mb-8 max-w-2xl">
        <Badge tone="mint">Public Citizen Service</Badge>
        <h1 className="mt-2 font-display text-3xl font-bold text-forest">
          Citizen Complaint Portal
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-slateink-muted">
          Report civic infrastructure issues in under a minute. Only the minimal details
          needed to resolve the incident are requested—no unnecessary personal data is
          collected.
        </p>
      </div>

      <div className="grid gap-8 lg:grid-cols-12">
        {/* Submission form */}
        <div className="lg:col-span-7 space-y-5">
          {confirmation && (
            <Card className="border-mint-border bg-[#F4FAF7] p-5">
              <div className="flex items-start gap-3">
                <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-forest" />
                <div className="flex-1">
                  <h2 className="font-display text-base font-bold text-forest">
                    Complaint Received Successfully
                  </h2>
                  <p className="mt-1 text-sm text-slateink-muted">{confirmation.message}</p>
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    <span className="rounded-lg bg-forest px-3 py-1.5 font-mono text-sm font-bold text-white">
                      {confirmation.complaint_id}
                    </span>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        navigator.clipboard?.writeText(confirmation.complaint_id);
                        toast.info('Complaint ID copied.');
                      }}
                    >
                      <Copy className="h-3.5 w-3.5" /> Copy ID
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      loading={matching}
                      onClick={() => handleCheckMatches(confirmation.complaint_id)}
                    >
                      <Sparkles className="h-3.5 w-3.5" /> Find Similar Incidents
                    </Button>
                  </div>

                  {matchResult && (
                    <div className="mt-4 rounded-xl border border-mint-border bg-white p-3.5 text-xs">
                      <p className="font-semibold text-forest">{matchResult.message}</p>
                      {matchResult.matches?.length > 0 && (
                        <ul className="mt-2.5 space-y-2">
                          {matchResult.matches.map((m) => (
                            <li
                              key={m.cluster_id}
                              className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-surface p-2.5"
                            >
                              <div className="min-w-0 flex-1">
                                <span className="font-bold text-forest">{m.code}</span> ·{' '}
                                <span className="font-medium text-slateink">{m.title}</span>
                                <p className="text-[11px] text-slateink-soft">{m.primary_location} · {m.distance_label}</p>
                              </div>
                              <Badge tone={m.is_duplicate_candidate ? 'mint' : 'neutral'}>
                                {(m.geo_adjusted_score * 100).toFixed(1)}% match
                              </Badge>
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </Card>
          )}

          <Card className="p-6">
            <h2 className="flex items-center gap-2 font-display text-lg font-bold text-forest">
              <FileText className="h-5 w-5" /> Submit a New Civic Complaint
            </h2>
            <form onSubmit={handleSubmit} className="mt-5 space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slateink">
                    Your Name <span className="font-normal text-slateink-soft">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={form.citizen_name}
                    onChange={(e) => update('citizen_name', e.target.value)}
                    placeholder="Anonymous if left blank"
                    className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm focus:border-forest focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slateink">
                    Submission Date *
                  </label>
                  <input
                    type="date"
                    value={form.submitted_date}
                    onChange={(e) => update('submitted_date', e.target.value)}
                    className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm focus:border-forest focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slateink">
                  Complaint Title *
                </label>
                <input
                  type="text"
                  value={form.title}
                  onChange={(e) => update('title', e.target.value)}
                  placeholder="e.g., Deep pothole near bus stop signal"
                  className={`w-full rounded-lg border px-3 py-2 text-sm focus:border-forest focus:outline-none ${
                    errors.title ? 'border-red-400' : 'border-[#CEDAD4]'
                  }`}
                />
                {errors.title && <p className="mt-1 text-xs text-red-700">{errors.title}</p>}
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slateink">
                  Complaint Description *
                </label>
                <textarea
                  rows={4}
                  value={form.description}
                  onChange={(e) => update('description', e.target.value)}
                  placeholder="Describe the problem, how long it has existed, and any safety hazards."
                  className={`w-full rounded-lg border px-3 py-2 text-sm focus:border-forest focus:outline-none ${
                    errors.description ? 'border-red-400' : 'border-[#CEDAD4]'
                  }`}
                />
                {errors.description && (
                  <p className="mt-1 text-xs text-red-700">{errors.description}</p>
                )}
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slateink">
                  Issue Category *
                </label>
                <div className="flex flex-wrap gap-2">
                  {CATEGORIES.map((cat) => {
                    const active = form.category === cat;
                    return (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => update('category', cat)}
                        className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                          active
                            ? 'border-forest bg-forest text-white'
                            : 'border-[#CEDAD4] bg-white text-slateink hover:bg-mint'
                        }`}
                      >
                        {cat}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slateink">
                    Area / Locality *
                  </label>
                  <input
                    type="text"
                    value={form.location}
                    onChange={(e) => update('location', e.target.value)}
                    placeholder="e.g., Indiranagar"
                    className={`w-full rounded-lg border px-3 py-2 text-sm focus:border-forest focus:outline-none ${
                      errors.location ? 'border-red-400' : 'border-[#CEDAD4]'
                    }`}
                  />
                  {errors.location && <p className="mt-1 text-xs text-red-700">{errors.location}</p>}
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slateink">
                    Landmark <span className="font-normal text-slateink-soft">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={form.landmark}
                    onChange={(e) => update('landmark', e.target.value)}
                    placeholder="e.g., Near CMH Metro Junction"
                    className="w-full rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm focus:border-forest focus:outline-none"
                  />
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slateink">
                    Severity Level *
                  </label>
                  <select
                    value={form.urgency}
                    onChange={(e) => update('urgency', e.target.value)}
                    className="w-full rounded-lg border border-[#CEDAD4] bg-white px-3 py-2 text-sm focus:border-forest focus:outline-none"
                  >
                    {URGENCY_LEVELS.map((u) => (
                      <option key={u} value={u}>{u}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slateink">
                    Latitude <span className="font-normal text-slateink-soft">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={form.latitude}
                    onChange={(e) => update('latitude', e.target.value)}
                    placeholder="e.g., 12.9719"
                    className={`w-full rounded-lg border px-3 py-2 text-sm tabular-nums focus:border-forest focus:outline-none ${
                      errors.latitude ? 'border-red-400' : 'border-[#CEDAD4]'
                    }`}
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slateink">
                    Longitude <span className="font-normal text-slateink-soft">(optional)</span>
                  </label>
                  <input
                    type="text"
                    value={form.longitude}
                    onChange={(e) => update('longitude', e.target.value)}
                    placeholder="e.g., 77.6412"
                    className={`w-full rounded-lg border px-3 py-2 text-sm tabular-nums focus:border-forest focus:outline-none ${
                      errors.longitude ? 'border-red-400' : 'border-[#CEDAD4]'
                    }`}
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slateink">
                  Photo Attachment <span className="font-normal text-slateink-soft">(optional, PNG/JPG/WEBP ≤ 5 MB)</span>
                </label>
                <label className="flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-dashed border-[#B7C9C0] bg-surface px-4 py-3 text-xs font-medium text-forest hover:bg-mint">
                  <Upload className="h-4 w-4" />
                  {uploading
                    ? 'Uploading image…'
                    : form.image_path
                    ? 'Photo attached — click to replace'
                    : 'Choose image to attach'}
                  <input
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={handleImageUpload}
                    className="sr-only"
                  />
                </label>
              </div>

              <div className="pt-2">
                <Button type="submit" loading={submitting} size="lg" className="w-full sm:w-auto">
                  Submit Complaint
                </Button>
              </div>
            </form>
          </Card>
        </div>

        {/* Complaint ID Tracker */}
        <div className="lg:col-span-5 space-y-5">
          <Card className="p-6">
            <h2 className="flex items-center gap-2 font-display text-lg font-bold text-forest">
              <Search className="h-5 w-5" /> Track Your Complaint
            </h2>
            <p className="mt-1 text-xs text-slateink-muted">
              Enter your unique complaint ID (for example, <code className="rounded bg-surface-subtle px-1.5 py-0.5 font-mono">CS-2026-0001</code> or <code className="rounded bg-surface-subtle px-1.5 py-0.5 font-mono">CS-DEMO-0001</code>) to check its status and cluster assignment.
            </p>
            <form onSubmit={handleLookup} className="mt-4 flex gap-2">
              <input
                type="text"
                value={lookupId}
                onChange={(e) => setLookupId(e.target.value)}
                placeholder="Enter Complaint ID…"
                aria-label="Complaint ID"
                className="flex-1 rounded-lg border border-[#CEDAD4] px-3 py-2 text-sm focus:border-forest focus:outline-none"
              />
              <Button type="submit" loading={lookupLoading}>
                Check
              </Button>
            </form>

            {lookupError && (
              <div className="mt-4 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800">
                <AlertCircle className="h-4 w-4 shrink-0" /> {lookupError}
              </div>
            )}

            {lookupData && (
              <div className="mt-4 rounded-xl border border-[#DCE5E0] bg-surface p-4 space-y-2.5 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-forest">
                    {lookupData.complaint_id}
                  </span>
                  <Badge tone="mint">{lookupData.category}</Badge>
                </div>
                <p className="font-semibold text-forest">{lookupData.title}</p>
                <p className="text-xs leading-relaxed text-slateink-muted">
                  {lookupData.description}
                </p>
                <div className="flex flex-wrap gap-x-4 gap-y-1 pt-1 text-xs text-slateink-soft">
                  <span className="flex items-center gap-1">
                    <MapPin className="h-3 w-3" /> {lookupData.location}
                  </span>
                  <span>{lookupData.submitted_date}</span>
                  <span>Severity: <strong className="text-slateink">{lookupData.urgency}</strong></span>
                </div>
                {lookupData.image_path && (
                  <img
                    src={resolveAssetUrl(lookupData.image_path)}
                    alt="Attached complaint evidence"
                    className="mt-2 max-h-40 rounded-lg border border-[#DCE5E0] object-cover"
                  />
                )}
                <div className="border-t border-[#DCE5E0] pt-2.5">
                  {lookupData.assigned_cluster ? (
                    <div className="space-y-1">
                      <p className="text-[11px] font-semibold uppercase tracking-wide text-slateink-soft">
                        Assigned Incident Cluster
                      </p>
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-xs font-bold text-forest">
                          {lookupData.assigned_cluster.code}: {lookupData.assigned_cluster.title}
                        </span>
                        <PriorityBadge
                          level={lookupData.assigned_cluster.priority_level}
                          score={lookupData.assigned_cluster.priority_score}
                        />
                      </div>
                      <p className="text-[11px] text-slateink-muted">
                        Grouped with {lookupData.assigned_cluster.complaint_count} total report(s).
                      </p>
                    </div>
                  ) : (
                    <p className="text-xs text-slateink-muted">
                      Stored in the database and ready for the next semantic clustering run.
                    </p>
                  )}
                </div>
              </div>
            )}
          </Card>

          <AlertBanner type="info" title="Privacy & Transparency">
            CivicSense AI does not collect phone numbers, emails, or home addresses. Optional
            GPS coordinates are used solely to distinguish physically separate incidents—never
            fabricated if left blank.
          </AlertBanner>
        </div>
      </div>
    </div>
  );
}
