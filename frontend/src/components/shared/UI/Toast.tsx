import React from 'react';
import { usePlatformStore } from '@stores/platformStore';

export const ToastContainer: React.FC = () => {
  const toasts = usePlatformStore(state => state.toasts);
  const removeToast = usePlatformStore(state => state.removeToast);

  if (toasts.length === 0) return null;

  return (
    <div className="toast-container">
      {toasts.map(toast => (
        <div key={toast.id} className={`toast toast-${toast.type}`}>
          <div className="flex items-start">
            <div className="flex-1">
              <h4 className="font-semibold">{toast.title}</h4>
              <p className="text-sm mt-1">{toast.message}</p>
            </div>
            <button
              onClick={() => removeToast(toast.id)}
              className="ml-4 text-white hover:opacity-75"
            >
              <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};
