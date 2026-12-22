import React from 'react';
import { AlertTriangle, CheckCircle2, Info, Loader2, ChevronLeft, ChevronRight } from 'lucide-react';

export function Card({ children, className = '' }) {
  return (
    <div
      className={`rounded-xl border border-[#DCE5E0] bg-white shadow-card ${className}`}
    >
      {children}
    </div>
  );
}

export function PageHeader({ title, subtitle, actions, badge }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="font-display text-2xl font-bold text-forest">{title}</h1>
          {badge}
        </div>
        {subtitle && (
          <p className="mt-1 max-w-2xl text-sm text-slateink-muted">{subtitle}</p>
        )}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  className = '',
  ...props
}) {
  const base =
    'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-55';
  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-sm',
  };
  const variants = {
    primary: 'bg-forest text-white hover:bg-forest-light shadow-sm',
    secondary: 'bg-mint text-forest border border-mint-border hover:bg-mint-strong',
    outline: 'bg-white text-slateink border border-[#CEDAD4] hover:bg-surface-subtle',
    amber: 'bg-amberwarm text-forest-dark hover:brightness-95 font-semibold',
    danger: 'bg-red-700 text-white hover:bg-red-800',
    ghost: 'text-slateink-muted hover:bg-surface-subtle hover:text-forest',
  };
  return (
    <button
      className={`${base} ${sizes[size] || sizes.md} ${variants[variant] || variants.primary} ${className}`}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
}

export function PriorityBadge({ level, score }) {
  const map = {
    Critical: 'bg-[#FEF3F2] text-[#B42318] border-[#F5C2C0]',
    High: 'bg-[#FFFBEB] text-[#B45309] border-[#F3D8A0]',
    Medium: 'bg-[#EAF5F0] text-[#123B35] border-[#C5DDD2]',
    Low: 'bg-[#F1F5F9] text-[#475569] border-[#D8E0E8]',
  };
  const dot = {
    Critical: 'bg-[#B42318]',
    High: 'bg-[#D97706]',
    Medium: 'bg-[#1A524A]',
    Low: 'bg-[#64748B]',
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${
        map[level] || map.Low
      }`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dot[level] || dot.Low}`} />
      {level}
      {score !== undefined && score !== null && (
        <span className="tabular-nums opacity-80">· {Number(score).toFixed(0)}</span>
      )}
    </span>
  );
}

export function Badge({ children, tone = 'neutral', className = '' }) {
  const map = {
    mint: 'bg-mint text-forest border-mint-border',
    amber: 'bg-amberwarm-soft text-amberwarm-dark border-[#EDD39B]',
    danger: 'bg-[#FEF3F2] text-[#B42318] border-[#F5C2C0]',
    neutral: 'bg-surface-subtle text-slateink-muted border-[#DCE5E0]',
  };
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap ${
        map[tone] || map.neutral
      } ${className}`}
    >
      {children}
    </span>
  );
}

export function StatCard({ label, value, subtext, icon: Icon, accent = 'forest' }) {
  const iconStyles = {
    forest: 'bg-mint text-forest',
    amber: 'bg-amberwarm-soft text-amberwarm-dark',
    danger: 'bg-[#FEF3F2] text-[#B42318]',
  };
  return (
    <Card className="p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium text-slateink-muted">{label}</p>
          <p className="mt-1.5 font-display text-2xl font-bold text-forest tabular-nums sm:text-[26px]">
            {value}
          </p>
          {subtext && (
            <p className="mt-1 text-xs text-slateink-soft">{subtext}</p>
          )}
        </div>
        {Icon && (
          <div className={`rounded-lg p-2.5 ${iconStyles[accent] || iconStyles.forest}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </Card>
  );
}

export function AlertBanner({ type = 'info', title, children, action }) {
  const styles = {
    info: 'bg-mint border-mint-border text-forest',
    warning: 'bg-amberwarm-soft border-[#EDD39B] text-[#7A5110]',
    danger: 'bg-[#FEF3F2] border-[#F5C2C0] text-[#912018]',
    success: 'bg-mint border-mint-border text-forest',
  };
  const Icon =
    type === 'warning' || type === 'danger'
      ? AlertTriangle
      : type === 'success'
      ? CheckCircle2
      : Info;
  return (
    <div className={`flex flex-col gap-3 rounded-xl border p-4 sm:flex-row sm:items-start sm:justify-between ${styles[type] || styles.info}`}>
      <div className="flex items-start gap-3">
        <Icon className="mt-0.5 h-5 w-5 shrink-0" />
        <div className="text-sm">
          {title && <p className="font-semibold">{title}</p>}
          <div className={title ? 'mt-0.5 opacity-90' : ''}>{children}</div>
        </div>
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function LoadingState({ label = 'Loading data…' }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-[#DCE5E0] bg-white py-14 text-slateink-muted">
      <Loader2 className="h-7 w-7 animate-spin text-forest" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <Card className="flex flex-col items-center justify-center px-6 py-14 text-center">
      {Icon && (
        <div className="mb-3 rounded-full bg-mint p-3 text-forest">
          <Icon className="h-6 w-6" />
        </div>
      )}
      <h3 className="font-display text-base font-semibold text-forest">{title}</h3>
      {description && (
        <p className="mt-1.5 max-w-md text-sm text-slateink-muted">{description}</p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </Card>
  );
}

export function Pagination({ page, pageSize, total, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  if (total === 0) return null;
  const start = (page - 1) * pageSize + 1;
  const end = Math.min(total, page * pageSize);
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 pt-4 text-xs text-slateink-muted">
      <p className="tabular-nums">
        Showing <span className="font-semibold text-forest">{start}–{end}</span> of{' '}
        <span className="font-semibold text-forest">{total}</span> records
      </p>
      <div className="flex items-center gap-1.5">
        <Button
          variant="outline"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          aria-label="Previous page"
        >
          <ChevronLeft className="h-3.5 w-3.5" /> Prev
        </Button>
        <span className="px-2 font-medium text-forest tabular-nums">
          {page} / {totalPages}
        </span>
        <Button
          variant="outline"
          size="sm"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          aria-label="Next page"
        >
          Next <ChevronRight className="h-3.5 w-3.5" />
        </Button>
      </div>
    </div>
  );
}

export const PRIORITY_COLORS = {
  Critical: '#B42318',
  High: '#D97706',
  Medium: '#123B35',
  Low: '#64748B',
};

export const CATEGORIES = [
  'Road damage',
  'Water leakage',
  'Garbage accumulation',
  'Streetlight failure',
  'Drainage problems',
  'Other civic issues',
];

export const URGENCY_LEVELS = ['Low', 'Medium', 'High', 'Critical'];
