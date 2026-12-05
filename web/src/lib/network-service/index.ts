/**
 * Network Service Library - Public API
 *
 * Shared library for network service management across sc-oam-app.
 * Provides types, API client, and utility functions for managing
 * remote container/service connections.
 */

export type {
  NetworkService,
  NetworkServiceInput,
  NetworkSettings,
  ConnectionTestResult,
  DiscoveredService,
  ServiceConfig,
} from './types';

export {
  fetchSettings,
  saveSettings,
  getNetworkSettings,
  saveNetworkSettings,
  testConnection,
  discoverServices,
  pingService,
  generateServiceId,
  formatServiceName,
  isLocalService,
} from './client';