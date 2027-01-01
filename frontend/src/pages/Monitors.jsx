import { Pause, Play, Plus, Radio, Search, Trash2 } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getApiErrorMessage } from '../api/axiosClient';
import { monitorApi } from '../api/monitorApi';
import {
  Button,
  Card,
  ConfirmDialog,
  EmptyState,
  Skeleton,
  StatusBadge,
} from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { usePolling } from '../hooks/usePolling';
import { formatLatency, formatRelativeTime } from '../utils/formatters';

export default function Monitors() {
  const { addToast } = useToast();
  const [data, setData] = useState({ items: [], total: 0 });
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ search: '', type: '', status: '' });
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadMonitors = useCallback(async () => {
    try {
      const params = {};
      if (filters.search) params.search = filters.search;
      if (filters.type) params.type = filters.type;
      if (filters.status) params.status = filters.status;
      const res = await monitorApi.list(params);
      setData(res);
    } catch (err) {
      addToast(getApiErrorMessage(err, 'Failed to load monitors'), 'error');
    } finally {
      setLoading(false);
    }
  }, [filters, addToast]);

  useEffect(() => {
    loadMonitors();
  }, [loadMonitors]);

  usePolling(loadMonitors, 20000);

  const handleToggle = async (monitor) => {
    try {
      await monitorApi.toggleStatus(monitor.id, !monitor.is_active);
      addToast(monitor.is_active ? 'Monitor paused.' : 'Monitor resumed.', 'success');
      loadMonitors();
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await monitorApi.remove(deleteTarget.id);
      addToast('Monitor deleted.', 'success');
      setDeleteTarget(null);
      loadMonitors();
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Monitors</h1>
          <p className="text-sm text-slate-500">
            Track websites and REST API endpoints automatically.
          </p>
        </div>
        <Link to="/monitors/new">
          <Button>
            <Plus className="h-4 w-4" /> Add monitor
          </Button>
        </Link>
      </div>

      <Card className="p-4">
        <div className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              placeholder="Search by name or URL..."
              value={filters.search}
              onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20"
            />
          </div>
          <select
            value={filters.type}
            onChange={(e) => setFilters({ ...filters, type: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All types</option>
            <option value="WEBSITE">Website</option>
            <option value="API">API</option>
          </select>
          <select
            value={filters.status}
            onChange={(e) => setFilters({ ...filters, status: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All statuses</option>
            <option value="UP">UP</option>
            <option value="DOWN">DOWN</option>
            <option value="PENDING">PENDING</option>
            <option value="PAUSED">PAUSED</option>
          </select>
        </div>
      </Card>

      {loading ? (
        <Card className="space-y-3 p-6">
          <Skeleton className="h-10" />
          <Skeleton className="h-10" />
          <Skeleton className="h-10" />
        </Card>
      ) : data.items.length === 0 ? (
        <EmptyState
          icon={Radio}
          title="No monitors yet"
          description="Add your first website or API endpoint to start tracking uptime and latency."
          action={
            <Link to="/monitors/new">
              <Button>
                <Plus className="h-4 w-4" /> Create monitor
              </Button>
            </Link>
          }
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Monitor</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Latency</th>
                  <th className="px-4 py-3">Interval</th>
                  <th className="px-4 py-3">Last check</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((m) => (
                  <tr key={m.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link
                        to={`/monitors/${m.id}`}
                        className="font-semibold text-slate-900 hover:text-brand-600"
                      >
                        {m.name}
                      </Link>
                      <p className="max-w-xs truncate text-xs text-slate-500">{m.url}</p>
                    </td>
                    <td className="px-4 py-3 text-xs font-medium text-slate-600">
                      {m.type === 'API' ? `${m.http_method} API` : 'Website'}
                      {m.tag && (
                        <span className="ml-2 rounded bg-slate-100 px-1.5 py-0.5 text-slate-500">
                          {m.tag}
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={m.current_status} showDot />
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700">
                      {formatLatency(m.last_response_time_ms)}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">{m.interval_seconds}s</td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {formatRelativeTime(m.last_checked_at)}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => handleToggle(m)}
                          title={m.is_active ? 'Pause' : 'Resume'}
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                        >
                          {m.is_active ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeleteTarget(m)}
                          title="Delete"
                          className="rounded-lg p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete monitor?"
        message={`This will permanently delete "${deleteTarget?.name}" and all its historical check results and incidents.`}
        confirmLabel="Delete monitor"
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
