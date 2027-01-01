import { AlertOctagon } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getApiErrorMessage } from '../api/axiosClient';
import { incidentApi } from '../api/incidentApi';
import { Card, EmptyState, Skeleton, StatusBadge } from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { usePolling } from '../hooks/usePolling';
import { formatDateTime, formatDuration } from '../utils/formatters';

export default function Incidents() {
  const { addToast } = useToast();
  const [data, setData] = useState({ items: [], total: 0 });
  const [statusFilter, setStatusFilter] = useState('');
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const params = statusFilter ? { status: statusFilter } : {};
      setData(await incidentApi.list(params));
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, addToast]);

  useEffect(() => {
    load();
  }, [load]);

  usePolling(load, 20000);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Incidents</h1>
          <p className="text-sm text-slate-500">
            Track outages, failure streaks, recovery times, and AI diagnostics.
          </p>
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="">All statuses</option>
          <option value="OPEN">OPEN</option>
          <option value="INVESTIGATING">INVESTIGATING</option>
          <option value="RESOLVED">RESOLVED</option>
        </select>
      </div>

      {loading ? (
        <Card className="space-y-3 p-6">
          <Skeleton className="h-10" />
          <Skeleton className="h-10" />
        </Card>
      ) : data.items.length === 0 ? (
        <EmptyState
          icon={AlertOctagon}
          title="No incidents recorded"
          description="All monitored services look calm. Incidents appear automatically when consecutive failures exceed your threshold."
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Incident</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Reason</th>
                  <th className="px-4 py-3">Failed checks</th>
                  <th className="px-4 py-3">Started</th>
                  <th className="px-4 py-3">Downtime</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((inc) => (
                  <tr key={inc.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link
                        to={`/incidents/${inc.id}`}
                        className="font-semibold text-slate-900 hover:text-brand-600"
                      >
                        {inc.title}
                      </Link>
                      <p className="text-xs text-slate-500">{inc.monitor_name}</p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={inc.status} />
                    </td>
                    <td className="px-4 py-3 text-xs font-mono text-slate-600">
                      {inc.failure_reason}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700">{inc.failed_checks_count}</td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {formatDateTime(inc.started_at)}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700">
                      {formatDuration(inc.downtime_seconds)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
