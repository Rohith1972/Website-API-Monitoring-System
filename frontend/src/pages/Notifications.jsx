import { Bell } from 'lucide-react';
import { useEffect, useState } from 'react';
import { getApiErrorMessage } from '../api/axiosClient';
import { notificationApi } from '../api/notificationApi';
import { Card, EmptyState, Skeleton, StatusBadge } from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { formatDateTime } from '../utils/formatters';

export default function Notifications() {
  const { addToast } = useToast();
  const [data, setData] = useState({ items: [], total: 0 });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    notificationApi
      .list()
      .then(setData)
      .catch((err) => addToast(getApiErrorMessage(err), 'error'))
      .finally(() => setLoading(false));
  }, [addToast]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Notifications</h1>
        <p className="text-sm text-slate-500">
          Audit log of alert deliveries across Email, Telegram, Discord, and webhooks.
        </p>
      </div>

      {loading ? (
        <Card className="space-y-3 p-6">
          <Skeleton className="h-10" />
          <Skeleton className="h-10" />
        </Card>
      ) : data.items.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No alerts sent yet"
          description="Notifications appear here when incidents open, recover, or SSL certificates approach expiry."
        />
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Event</th>
                  <th className="px-4 py-3">Channel</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Recipient</th>
                  <th className="px-4 py-3">Summary</th>
                  <th className="px-4 py-3">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((n) => (
                  <tr key={n.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 text-xs font-semibold text-slate-800">{n.event_type}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">{n.channel}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={n.status} />
                    </td>
                    <td className="px-4 py-3 text-xs font-mono text-slate-500">
                      {n.recipient_masked || '—'}
                    </td>
                    <td className="max-w-xs truncate px-4 py-3 text-xs text-slate-600">
                      {n.last_error || n.payload_summary || '—'}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-500">
                      {formatDateTime(n.sent_at || n.created_at)}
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
