import { ArrowLeft, Pause, Pencil, Play, ShieldCheck, Trash2, Zap } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { analyticsApi } from '../api/analyticsApi';
import { getApiErrorMessage } from '../api/axiosClient';
import { monitorApi } from '../api/monitorApi';
import { ResponseTimeChart } from '../components/charts/Charts';
import { Button, Card, ConfirmDialog, Skeleton, StatusBadge } from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { formatDateTime, formatLatency, formatUptime } from '../utils/formatters';

export default function MonitorDetails() {
  const { monitorId } = useParams();
  const navigate = useNavigate();
  const { addToast } = useToast();
  const [monitor, setMonitor] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [results, setResults] = useState([]);
  const [sslChecks, setSslChecks] = useState([]);
  const [testing, setTesting] = useState(false);
  const [checkingSsl, setCheckingSsl] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadAll = useCallback(async () => {
    try {
      const [mon, ana, res, ssl] = await Promise.all([
        monitorApi.get(monitorId),
        analyticsApi.getMonitorAnalytics(monitorId, { range: '24h' }),
        monitorApi.getResults(monitorId, { page_size: 20 }),
        monitorApi.getSsl(monitorId),
      ]);
      setMonitor(mon);
      setAnalytics(ana);
      setResults(res.items);
      setSslChecks(ssl);
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
      navigate('/monitors');
    } finally {
      setLoading(false);
    }
  }, [monitorId, navigate, addToast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleManualTest = async () => {
    setTesting(true);
    try {
      const outcome = await monitorApi.testCheck(monitorId);
      addToast(`Test check completed: ${outcome.status} (HTTP ${outcome.status_code ?? '—'})`, outcome.status === 'UP' ? 'success' : 'error');
      loadAll();
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setTesting(false);
    }
  };

  const handleSslCheck = async () => {
    setCheckingSsl(true);
    try {
      const data = await monitorApi.checkSsl(monitorId);
      addToast(
        data?.is_valid ? `SSL valid (${data.days_remaining}d left)` : 'SSL check flagged an issue',
        data?.is_valid ? 'success' : 'error'
      );
      loadAll();
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setCheckingSsl(false);
    }
  };

  const handleToggle = async () => {
    try {
      await monitorApi.toggleStatus(monitor.id, !monitor.is_active);
      addToast(monitor.is_active ? 'Monitor paused.' : 'Monitor resumed.', 'success');
      loadAll();
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    }
  };

  const handleDelete = async () => {
    try {
      await monitorApi.remove(monitor.id);
      addToast('Monitor deleted.', 'success');
      navigate('/monitors');
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    }
  };

  if (loading || !monitor) return <Skeleton className="h-96 w-full" />;

  const latestSsl = sslChecks[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link to="/monitors" className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to monitors
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">{monitor.name}</h1>
            <StatusBadge status={monitor.current_status} showDot />
          </div>
          <p className="mt-1 text-sm text-slate-500">{monitor.url}</p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={handleManualTest} loading={testing}>
            <Zap className="h-4 w-4" /> Test check
          </Button>
          <Button variant="secondary" onClick={handleToggle}>
            {monitor.is_active ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
            {monitor.is_active ? 'Pause' : 'Resume'}
          </Button>
          <Link to={`/monitors/${monitor.id}/edit`}>
            <Button variant="secondary">
              <Pencil className="h-4 w-4" /> Edit
            </Button>
          </Link>
          <Button variant="danger" onClick={() => setConfirmDelete(true)}>
            <Trash2 className="h-4 w-4" /> Delete
          </Button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <span className="text-xs text-slate-500">24h uptime</span>
          <p className="mt-1 text-xl font-bold text-emerald-600">{formatUptime(analytics?.uptime_percentage)}</p>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-slate-500">Avg latency</span>
          <p className="mt-1 text-xl font-bold text-slate-900">{formatLatency(analytics?.avg_response_time_ms)}</p>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-slate-500">Expected status</span>
          <p className="mt-1 text-xl font-bold text-slate-900">HTTP {monitor.expected_status_code}</p>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-slate-500">Interval / Threshold</span>
          <p className="mt-1 text-xl font-bold text-slate-900">
            {monitor.interval_seconds}s / {monitor.failure_threshold} fails
          </p>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-6 lg:col-span-2">
          <h2 className="mb-4 text-base font-semibold text-slate-900">Response time (24h)</h2>
          <ResponseTimeChart data={analytics?.series || []} />
        </Card>

        <Card className="p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
              <ShieldCheck className="h-4.5 w-4.5 text-brand-600" /> SSL Certificate
            </h2>
            <Button size="sm" variant="secondary" onClick={handleSslCheck} loading={checkingSsl}>
              Check now
            </Button>
          </div>
          {latestSsl ? (
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-500">Status</span>
                <StatusBadge status={latestSsl.is_valid ? 'UP' : 'DOWN'} />
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Days remaining</span>
                <span className="font-semibold">{latestSsl.days_remaining ?? '—'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Issuer</span>
                <span className="max-w-[160px] truncate text-right">{latestSsl.issuer || '—'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Expires</span>
                <span>{formatDateTime(latestSsl.valid_to)}</span>
              </div>
              {latestSsl.error_message && (
                <p className="rounded-lg bg-rose-50 p-2 text-xs text-rose-700">{latestSsl.error_message}</p>
              )}
            </div>
          ) : (
            <p className="text-sm text-slate-500">No SSL check recorded yet.</p>
          )}
        </Card>
      </div>

      <Card className="overflow-hidden">
        <div className="border-b border-slate-200 px-6 py-4">
          <h2 className="text-base font-semibold text-slate-900">Recent check history</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">HTTP Code</th>
                <th className="px-4 py-3">Latency</th>
                <th className="px-4 py-3">Error / Detail</th>
                <th className="px-4 py-3">Checked at</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {results.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No checks yet. Click "Test check" above to run one immediately.
                  </td>
                </tr>
              ) : (
                results.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-3"><StatusBadge status={r.status} /></td>
                    <td className="px-4 py-3 text-xs text-slate-500">{r.check_source}</td>
                    <td className="px-4 py-3 text-xs font-mono">{r.status_code ?? '—'}</td>
                    <td className="px-4 py-3 text-xs">{formatLatency(r.response_time_ms)}</td>
                    <td className="max-w-xs truncate px-4 py-3 text-xs text-slate-600">
                      {r.error_message || r.validation_detail || 'OK'}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">{formatDateTime(r.checked_at)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <ConfirmDialog
        open={confirmDelete}
        title="Delete monitor?"
        message={`Permanently delete "${monitor.name}" and all related history?`}
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  );
}
