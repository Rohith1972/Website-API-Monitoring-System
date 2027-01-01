import {
  Activity,
  AlertOctagon,
  ArrowUpRight,
  CheckCircle2,
  Clock,
  Plus,
  Radio,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { analyticsApi } from '../api/analyticsApi';
import { getApiErrorMessage } from '../api/axiosClient';
import { ResponseTimeChart, UptimeChart } from '../components/charts/Charts';
import { Button, Card, Skeleton, StatusBadge } from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { usePolling } from '../hooks/usePolling';
import { formatLatency, formatRelativeTime, formatUptime } from '../utils/formatters';

function StatCard({ label, value, icon: Icon, accent = 'text-brand-600 bg-brand-50' }) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-slate-500">{label}</span>
        <div className={`flex h-8 w-8 items-center justify-center rounded-lg ${accent}`}>
          <Icon className="h-4 w-4" />
        </div>
      </div>
      <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
    </Card>
  );
}

export default function Dashboard() {
  const { addToast } = useToast();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      setSummary(await analyticsApi.getDashboard());
    } catch (err) {
      addToast(getApiErrorMessage(err, 'Failed to load dashboard'), 'error');
    } finally {
      setLoading(false);
    }
  }, [addToast]);

  useEffect(() => {
    load();
  }, [load]);

  usePolling(load, 20000);

  if (loading || !summary) {
    return (
      <div className="space-y-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          {[...Array(6)].map((_, i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
          <p className="text-sm text-slate-500">
            Real-time overview of service availability and response latency.
          </p>
        </div>
        <Link to="/monitors/new">
          <Button>
            <Plus className="h-4 w-4" /> Add monitor
          </Button>
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard label="Total monitors" value={summary.total_monitors} icon={Radio} />
        <StatCard
          label="Monitors UP"
          value={summary.up_monitors}
          icon={CheckCircle2}
          accent="text-emerald-600 bg-emerald-50"
        />
        <StatCard
          label="Monitors DOWN"
          value={summary.down_monitors}
          icon={XCircle}
          accent="text-rose-600 bg-rose-50"
        />
        <StatCard
          label="Active incidents"
          value={summary.active_incidents}
          icon={AlertOctagon}
          accent="text-amber-600 bg-amber-50"
        />
        <StatCard
          label="24h uptime"
          value={formatUptime(summary.overall_uptime_percentage)}
          icon={Activity}
          accent="text-emerald-600 bg-emerald-50"
        />
        <StatCard
          label="Avg latency"
          value={formatLatency(summary.avg_response_time_ms)}
          icon={Clock}
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Response time (24h)</h2>
          <ResponseTimeChart data={summary.response_time_trend} />
        </Card>
        <Card className="p-6">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Uptime trend (24h)</h2>
          <UptimeChart data={summary.response_time_trend} />
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Recent incidents</h2>
            <Link to="/incidents" className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline">
              View all <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {summary.recent_incidents.length === 0 ? (
            <p className="text-sm text-slate-500">No incidents recorded yet.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {summary.recent_incidents.map((inc) => (
                <li key={inc.id} className="flex items-center justify-between py-3">
                  <div className="min-w-0 pr-3">
                    <Link
                      to={`/incidents/${inc.id}`}
                      className="block truncate text-sm font-semibold text-slate-900 hover:text-brand-600"
                    >
                      {inc.title}
                    </Link>
                    <p className="text-xs text-slate-500">{formatRelativeTime(inc.started_at)}</p>
                  </div>
                  <StatusBadge status={inc.status} />
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Recent checks</h2>
            <Link to="/monitors" className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline">
              Monitors <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {summary.recent_activity.length === 0 ? (
            <p className="text-sm text-slate-500">
              No checks recorded yet. Add a monitor or trigger a manual test check.
            </p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {summary.recent_activity.map((item) => (
                <li key={item.id} className="flex items-center justify-between py-2.5 text-sm">
                  <div className="min-w-0 pr-3">
                    <Link
                      to={`/monitors/${item.monitor_id}`}
                      className="font-medium text-slate-900 hover:text-brand-600"
                    >
                      {item.monitor_name}
                    </Link>
                    <p className="text-xs text-slate-500">
                      HTTP {item.status_code ?? '—'} · {formatLatency(item.response_time_ms)} ·{' '}
                      {formatRelativeTime(item.checked_at)}
                    </p>
                  </div>
                  <StatusBadge status={item.status} />
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
