import React from 'react';
import { FlatSidebar } from './FlatSidebar';

interface RefDbSidebarProps {
  isDarkTheme?: boolean;
}

const REF_DB_ITEMS = [
  { id: 'create-database', label: 'Create Database', icon: '🗄️', route: '/refdb/create' },
  { id: 'manage-database', label: 'Manage Database', icon: '📂', route: '/refdb/manage' },
  { id: 'backup-restore', label: 'Backup & Restore', icon: '💾', route: '/refdb/backup-restore' },
  { id: 'table-viewer', label: 'Table Viewer', icon: '🔍', route: '/refdb/table-viewer' },
  { id: 'log-viewer', label: 'Log Viewer', icon: '📋', route: '/refdb/log-viewer' },
  { id: 'phase-status', label: 'Phase Status', icon: '📊', route: '/refdb/phase-status' },
  { id: 'job-history', label: 'Job History', icon: '📜', route: '/refdb/jobs' },
];

export function RefDbSidebar({ isDarkTheme = true }: RefDbSidebarProps): JSX.Element {
  return (
    <FlatSidebar
      items={REF_DB_ITEMS}
      title="Reference DB"
      isDarkTheme={isDarkTheme}
      defaultOpen={false}
    />
  );
}
