import React from 'react';
import PrimaryButton from './ui/PrimaryButton';
import { Settings, Clock } from 'lucide-react';

export default function Header({ user, onSettings, onHistory, onLogout }) {
  const shortName = user?.name?.split(' ')[0] || (user?.email || '').split('@')[0];
  return (
    <header className="bg-white border-b">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-primary-600 to-primary-700 text-white flex items-center justify-center font-semibold shadow">
            MI
          </div>
          <div>
            <h1 className="text-lg font-semibold text-gray-900">Mock Interview</h1>
            <div className="text-xs text-gray-500">Practice & grow — one session at a time</div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button onClick={onHistory} className="text-sm px-3 py-2 rounded-lg bg-surface-muted hover:bg-surface transition flex items-center gap-2">
            <Clock className="w-4 h-4" /> History
          </button>

          <button onClick={onSettings} className="text-sm px-3 py-2 rounded-lg bg-surface-muted hover:bg-surface transition flex items-center gap-2">
            <Settings className="w-4 h-4" /> Settings
          </button>

          <div className="flex items-center gap-3 bg-surface rounded-xl p-1 pr-2">
            <div className="w-9 h-9 rounded-lg bg-primary-100 flex items-center justify-center text-primary-700 font-semibold">
              {shortName?.[0]?.toUpperCase()}
            </div>
            <div className="text-sm leading-none">
              <div className="font-medium text-gray-800">{shortName}</div>
              <div className="text-xs text-gray-500">Free Plan</div>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
}
