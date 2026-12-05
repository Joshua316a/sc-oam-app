/**
 * Network Service Types
 *
 * Defines types for network service management - shared library for use
 * across the sc-oam-web frontend application.
 */

/** Individual network service definition */
export interface NetworkService {
  id: string;
  name: string;
  type: 'game-agent' | 'rsi-agent' | 'core' | string;
  host: string;
  port: string;
  enabled: boolean;
  connected: boolean;
  local: boolean;
}

/** Network service input for adding a new service */
export interface NetworkServiceInput {
  type: 'game-agent' | 'rsi-agent' | string;
  host: string;
  port: string;
}

/** Network settings configuration */
export interface NetworkSettings {
  host: string;
  port: string;
  services: NetworkService[];
}

/** Connection test result */
export interface ConnectionTestResult {
  success: boolean;
  message: string;
  responseTime?: number;
}

/** Broadcast discovery result from remote containers */
export interface DiscoveredService {
  id: string;
  name: string;
  type: string;
  host: string;
  port: string;
}

/** Service status */
export type ServiceStatus = 'disconnected' | 'connecting' | 'connected' | 'error';

/** Service configuration state */
export interface ServiceConfig {
  host: string;
  port: string;
  services: NetworkService[];
}