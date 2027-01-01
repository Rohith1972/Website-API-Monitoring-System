import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { useEffect, useState } from 'react';
import { getApiErrorMessage } from '../api/axiosClient';
import { monitorApi } from '../api/monitorApi';
import { reportApi } from '../api/reportApi';
import { Button, Card, StatusBadge } from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { formatDuration, formatLatency, formatUptime } from '../utils/formatters';

export default function Reports() {
  const { addToast } = useToast();
  const [monitors, setMonitors] = useState([]);
  const [monitorId, setMonitorId] = useState('');
  const [startAt, setStartAt] = useState('');
  const [endAt, setEndAt] = useState('');
  const [summary, setSummary] = useState([]);
  const [downloading, setDownloading] = useState('');

  useEffect(() => {
    monitorApi
      .list({ page_size: 100 })
      .then((res) => setMonitors(res.items))
      .catch((err) => addToast(getApiErrorMessage(err), 'error'));
  }, [addToast]);

  const buildParams = () => {
    const params = {};
    if (monitorId) params.monitor_id = monitorId;
    if (startAt) params.start_at = `${startAt}T00:00:00`;
    if (endAt) params.end_at = `${endAt}T23:59:59`;
    return params;
  };

  useEffect(() => {
    reportApi
      .getMonitors(buildParams())
      .then((res) => setSummary(res.items))
      .catch((err) => addToast(getApiErrorMessage(err), 'error'));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [monitorId, startAt, endAt]);

  const handleExport = async (format) => {
    setDownloading(format);
    try {
      await reportApi.exportFile(format, buildParams());
      addToast(`${format.toUpperCase()} report downloaded.`, 'success');
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setDownloading('');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Reports</h1>
          <p className="text-sm text-slate-500">
            Generate uptime, latency, SSL, and incident exports in CSV or PDF format.
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            loading={downloading === 'csv'}
            onClick={() => handleExport('csv')}
          >
            <FileSpreadsheet className="h-4 w-4" /> Export CSV
          </Button>
          <Button loading={downloading === 'pdf'} onClick={() => handleExport('pdf')}>
            <FileText className="h-4 w-4" /> Export PDF
          </Button>
        </div>
      </div>

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <select
            value={monitorId}
            onChange={(e) => setMonitorId(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="">All monitors</option>
            {monitors.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </select>
          <input
            type="date"
            value={startAt}
            onChange={(e) => setStartAt(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="date"
            value={endAt}
            onChange={(e) => setEndAt(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Monitor</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Uptime</th>
                <th className="px-4 py-3">Avg latency</th>
                <th className="px-4 py-3">Downtime</th>
                <th className="px-4 py-3">Incidents</th>
                <th className="px-4 py-3">SSL</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {summary.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    <Download className="mx-auto mb-2 h-5 w-5 text-slate-400" />
                    No monitor data available for the selected range.
                  </td>
                </tr>
              ) : (
                summary.map((r) => (
                  <tr key={r.monitor_id}>
                    <td className="px-4 py-3 font-medium text-slate-900">{r.name}</td>
                    <td className="px-4 py-3"><StatusBadge status={r.current_status} /></td>
                    <td className="px-4 py-3 text-xs font-semibold text-emerald-700">
                      {formatUptime(r.uptime_percentage)}
                    </td>
                    <td className="px-4 py-3 text-xs">{formatLatency(r.avg_response_time_ms)}</td>
                    <td className="px-4 py-3 text-xs">{formatDuration(r.total_downtime_seconds)}</td>
                    <td className="px-4 py-3 text-xs">{r.incident_count}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">{r.ssl_status}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
