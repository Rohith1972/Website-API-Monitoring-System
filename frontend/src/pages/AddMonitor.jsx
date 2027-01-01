import { ArrowLeft } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { getApiErrorMessage } from '../api/axiosClient';
import { monitorApi } from '../api/monitorApi';
import MonitorForm from '../components/forms/MonitorForm';
import { useToast } from '../context/ToastContext';

export default function AddMonitor() {
  const navigate = useNavigate();
  const { addToast } = useToast();
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (payload) => {
    setSubmitting(true);
    try {
      const created = await monitorApi.create(payload);
      addToast('Monitor created successfully!', 'success');
      navigate(`/monitors/${created.id}`);
    } catch (err) {
      addToast(getApiErrorMessage(err, 'Unable to create monitor.'), 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <Link
          to="/monitors"
          className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to monitors
        </Link>
        <h1 className="text-2xl font-bold text-slate-900">Add monitor</h1>
        <p className="text-sm text-slate-500">
          Configure automated HTTP checks for a website or REST API endpoint.
        </p>
      </div>

      <MonitorForm onSubmit={handleSubmit} submitting={submitting} submitLabel="Create monitor" />
    </div>
  );
}
