import { useEffect, useState } from 'react';
import { analyticsApi } from '../api/analyticsApi';
import { getApiErrorMessage } from '../api/axiosClient';
import { monitorApi } from '../api/monitorApi';
import {
  ResponseTimeChart,
  StatusDistributionChart,
  UptimeChart,
} from '../components/charts/Charts';
import { Card, Skeleton } from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { formatDuration, formatLatency, formatUptime } from '../utils/formatters';

export default function Analytics() {
  const { addToast } = useToast();
  const [monitors, setMonitors] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [range, setRange] = useState('24h');
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    monitorApi
      .list({ page_size: 100 })
      .then((res) => {
        setMonitors(res.items);
        if (res.items.length > 0) setSelectedId(String(res.items[0].id));
      })
      .catch((err) => addToast(getApiErrorMessage(err), 'error'))
      .finally(() => setLoading(false));
  }, [addToast]);

  useEffect(() => {
    if (!selectedId) return;
    analyticsApi
      .getMonitorAnalytics(selectedId, { range })
      .then(setAnalytics)
      .catch((err) => addToast(getApiErrorMessage(err), 'error'));
  }, [selectedId, range, addToast]);

  if (loading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Analytics</h1>
          <p className="text-sm text-slate-500">
            Inspect uptime, latency percentiles, and HTTP status codes per monitor.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            {monitors.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
          <select
            value={range}
            onChange={(e) => setRange(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="24h">Last 24h</option>
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
          </select>
        </div>
      </div>

      {!selectedId ? (
        <Card className="p-8 text-center text-sm text-slate-500">
          Add a monitor to view performance analytics.
        </Card>
      ) : !analytics ? (
        <Skeleton className="h-72 w-full" />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <Card className="p-4">
              <span className="text-xs text-slate-500">Uptime</span>
              <p className="mt-1 text-xl font-bold text-emerald-600">
                {formatUptime(analytics.uptime_percentage)}
              </p>
            </Card>
            <Card className="p-4">
              <span className="text-xs text-slate-500">Avg latency</span>
              <p className="mt-1 text-xl font-bold text-slate-900">
                {formatLatency(analytics.avg_response_time_ms)}
              </p>
            </Card>
            <Card className="p-4">
              <span className="text-xs text-slate-500">Min / Max</span>
              <p className="mt-1 text-base font-semibold text-slate-900">
                {formatLatency(analytics.min_response_time_ms)} /{' '}
                {formatLatency(analytics.max_response_time_ms)}
              </p>
            </Card>
            <Card className="p-4">
              <span className="text-xs text-slate-500">Checks (ok / fail)</span>
              <p className="mt-1 text-base font-semibold text-slate-900">
                {analytics.successful_checks} / {analytics.failed_checks}
              </p>
            </Card>
            <Card className="p-4">
              <span className="text-xs text-slate-500">Downtime</span>
              <p className="mt-1 text-xl font-bold text-rose-600">
                {formatDuration(analytics.total_downtime_seconds)}
              </p>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="p-6">
              <h2 className="mb-4 text-base font-semibold text-slate-900">Response time trend</h2>
              <ResponseTimeChart data={analytics.series} />
            </Card>
            <Card className="p-6">
              <h2 className="mb-4 text-base font-semibold text-slate-900">Uptime percentage</h2>
              <UptimeChart data={analytics.series} />
            </Card>
          </div>

          <Card className="p-6">
            <h2 className="mb-4 text-base font-semibold text-slate-900">HTTP status distribution</h2>
            <StatusDistributionChart data={analytics.status_code_distribution} />
          </Card>
        </>
      )}
    </div>
  );
}
