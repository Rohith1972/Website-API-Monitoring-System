import { ArrowLeft } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { getApiErrorMessage } from '../api/axiosClient';
import { monitorApi } from '../api/monitorApi';
import { Skeleton } from '../components/common/ui';
import MonitorForm from '../components/forms/MonitorForm';
import { useToast } from '../context/ToastContext';

export default function EditMonitor() {
  const { monitorId } = useParams();
  const navigate = useNavigate();
  const { addToast } = useToast();
  const [monitor, setMonitor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    monitorApi
      .get(monitorId)
      .then(setMonitor)
      .catch((err) => {
        addToast(getApiErrorMessage(err), 'error');
        navigate('/monitors');
      })
      .finally(() => setLoading(false));
  }, [monitorId, navigate, addToast]);

  const handleSubmit = async (payload) => {
    setSubmitting(true);
    try {
      await monitorApi.update(monitorId, payload);
      addToast('Monitor updated.', 'success');
      navigate(`/monitors/${monitorId}`);
    } catch (err) {
      addToast(getApiErrorMessage(err), 'error');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <Skeleton className="h-64 w-full" />;
  }

  return (
    <div className="space-y-6">
      <div>
        <Link
          to={`/monitors/${monitorId}`}
          className="mb-2 inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-800"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to monitor details
        </Link>
        <h1 className="text-2xl font-bold text-slate-900">Edit monitor</h1>
      </div>

      <MonitorForm
        initialData={monitor}
        onSubmit={handleSubmit}
        submitting={submitting}
        submitLabel="Update monitor"
      />
    </div>
  );
}
