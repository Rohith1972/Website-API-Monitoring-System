import { ArrowLeft, Sparkles } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { getApiErrorMessage } from '../api/axiosClient';
import { incidentApi } from '../api/incidentApi';
import { Button, Card, Skeleton, StatusBadge } from '../components/common/ui';
import { useToast } from '../context/ToastContext';
import { formatDateTime, formatDuration } from '../utils/formatters';

export default function IncidentDetails() {
  const { incidentId } = useParams();
  const navigate = useNavigate();
  const { addToast } = useToast();
  const [incident, setIncident] = useState(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);

  const load = useCallback(async () => {
    try {
      setIncident(await incidentApi.get(incidentId));
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
      navigate('/incidents');
    } finally {
      setLoading(false);
    }
  }, [incidentId, navigate, addToast]);

  useEffect(() => {
    load();
  }, [load]);

  const handleStatusChange = async (newStatus) => {
    try {
      setIncident(await incidentApi.updateStatus(incident.id, newStatus));
      addToast(`Incident marked ${newStatus}.`, 'success');
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    }
  };

  const handleAnalyze = async () => {
    setAnalyzing(true);
    try {
      await incidentApi.analyze(incident.id);
      addToast('AI incident analysis generated.', 'success');
      load();
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading || !incident) return <Skeleton className="h-96 w-full" />;

  const latestAi = incident.ai_analyses?.[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <Link to="/incidents" className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to incidents
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">{incident.title}</h1>
            <StatusBadge status={incident.status} />
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Monitor:{' '}
            <Link to={`/monitors/${incident.monitor_id}`} className="font-medium text-brand-600 hover:underline">
              {incident.monitor_name}
            </Link>{' '}
            ({incident.monitor_url})
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            value={incident.status}
            onChange={(e) => handleStatusChange(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-medium"
          >
            <option value="OPEN">OPEN</option>
            <option value="INVESTIGATING">INVESTIGATING</option>
            <option value="RESOLVED">RESOLVED</option>
          </select>
          <Button onClick={handleAnalyze} loading={analyzing}>
            <Sparkles className="h-4 w-4" /> Analyze with AI
          </Button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <span className="text-xs text-slate-500">Started</span>
          <p className="mt-1 text-sm font-semibold">{formatDateTime(incident.started_at)}</p>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-slate-500">Resolved</span>
          <p className="mt-1 text-sm font-semibold">{formatDateTime(incident.resolved_at)}</p>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-slate-500">Downtime</span>
          <p className="mt-1 text-sm font-semibold">{formatDuration(incident.downtime_seconds)}</p>
        </Card>
        <Card className="p-4">
          <span className="text-xs text-slate-500">Failed checks</span>
          <p className="mt-1 text-sm font-semibold">{incident.failed_checks_count}</p>
        </Card>
      </div>

      <Card className="p-6">
        <h2 className="text-base font-semibold text-slate-900">Failure details</h2>
        <p className="mt-2 text-sm font-mono text-rose-700">{incident.failure_reason}</p>
        <p className="mt-1 text-sm text-slate-700">{incident.failure_description}</p>
      </Card>

      <Card className="p-6">
        <div className="mb-4 flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900">
            <Sparkles className="h-4.5 w-4.5 text-brand-600" /> AI Incident Analysis
          </h2>
          {latestAi && (
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-600">
              {latestAi.provider} · {latestAi.model_name}
            </span>
          )}
        </div>

        {!latestAi ? (
          <p className="text-sm text-slate-500">
            Click "Analyze with AI" to generate sanitized diagnostics separating confirmed facts from possible causes.
          </p>
        ) : latestAi.status === 'FAILED' ? (
          <div className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">
            {latestAi.error_message || 'Analysis failed.'}
          </div>
        ) : (
          <div className="space-y-4 text-sm">
            <p className="rounded-lg bg-brand-50 p-3 font-medium text-brand-900">{latestAi.summary}</p>
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <h3 className="font-semibold text-slate-900">Confirmed facts</h3>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-slate-700">
                  {(latestAi.confirmed_facts || []).map((f, i) => <li key={i}>{f}</li>)}
                </ul>
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">Possible causes (unconfirmed)</h3>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-slate-700">
                  {(latestAi.possible_causes || []).map((c, i) => <li key={i}>{c}</li>)}
                </ul>
              </div>
            </div>
            <div>
              <h3 className="font-semibold text-slate-900">Technical explanation</h3>
              <p className="mt-1 text-slate-700">{latestAi.technical_explanation}</p>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <h3 className="font-semibold text-slate-900">Debugging steps</h3>
                <ol className="mt-1 list-decimal space-y-1 pl-5 text-slate-700">
                  {(latestAi.debugging_steps || []).map((s, i) => <li key={i}>{s}</li>)}
                </ol>
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">Suggested corrective actions</h3>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-slate-700">
                  {(latestAi.corrective_actions || []).map((a, i) => <li key={i}>{a}</li>)}
                </ul>
              </div>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
