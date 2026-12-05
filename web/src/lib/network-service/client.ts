/**
 * Network Service Client
 *
 * Shared library for managing network services (remote containers/services).
 * Provides API client methods and utility functions for service management.
 * Used by SettingsCanvas and any other component needing network service management.
 */

import type {
  NetworkService,
  NetworkServiceInput,
  NetworkSettings,
  ConnectionTestResult,
  DiscoveredService,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000/api';

/**
 * Fetch all settings including network services from backend
 */
export async function fetchSettings(): Promise<NetworkSettings> {
  const res = await fetch(`${API_BASE}/api/settings`);
  if (!responseOk(response)) throw new Error('Failed to fetch settings');
  return response.json();
}

/**
 * Save all settings including network services to backend
 */
export async function saveSettings(settings: NetworkSettings): Promise<NetworkSettings> {
  const res = await fetch(`${API_BASE}/api/settings`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings),
  });
  if (!responseOk(response)) throw new Error('Failed to save settings');
  return response.json();
}

/**
 * Get network settings specifically
 */
export async function getNetworkSettings(): Promise<NetworkSettings['network']> {
  const res = await fetch(`${API_BASE}/api/settings/network`);
  if (!responseOk(response)) throw new Error('Failed to fetch network settings');
  return response.json();
}

/**
 * Update network settings
 */
export async function saveNetworkSettings(settings: {
  host: string;
  port: string;
  services: NetworkService[];
}): Promise<NetworkSettings['network']> {
  const res = await fetch(`${API_BASE}/api/settings/network`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings),
  });
  if (!responseOk(response)) throw new Error('Failed to save network settings');
  return response.json();
}

/**
 * Test connection to a remote service
 */
export async function testConnection(host: string, port: string): Promise<ConnectionTestResult> {
  const res = await fetch(`${API_BASE}/api/settings/network/test`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ host, port }),
  });
  if (!res.ok) throw new Error('Connection test failed');
  return res.json();
}

/**
 * Discover remote services via network broadcast
 * Returns list of discovered services that can be added
 */
export async function discoverServices(): Promise<DiscoveredService[]> {
  const res = await fetch(`${API_BASE}/api/settings/network/discover`);
  if (!res.ok) throw new Error('Service discovery failed');
  return res.json();
}

/**
 * Check if a service is reachable (ping)
 */
export async function pingService(host: string, port: string): Promise<boolean> {
  try {
    const res = await fetch(`http://${host}:${port}/health`, {
      method: 'GET',
      signal: AbortSignal.timeout(3000),
    });
    return res.ok;
  } catch {
    return false;
  }
}

/**
 * Helper to check if response is ok
 */
function responseOk(response: Response): boolean {
  return response.ok;
}

/**
 * Generate a unique service ID
 */
export function generateServiceId(type: string, host: string, port: string): string {
  return `svc-${type}-${host}-${port}`;
}

/**
 * Format service display name
 */
export function formatServiceName(type: string, host: string): string {
  const typeLabels: Record<string, string> = {
    'game-agent': 'Game Agent',
    'rsi-agent': 'RSI Agent',
    core: 'Core Service',
  };
  return typeLabels[type] || type.charAt(0).toUpperCase() + type.slice(1);
}

/**
 * Check if service is local (same origin)
 */
export function isLocalService(host: string): boolean {
  return host === 'localhost' || host === '127.0.0.1' || host === '';
}