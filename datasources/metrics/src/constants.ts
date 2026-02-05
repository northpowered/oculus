import { DEFAULT_API_PATH_PREFIX } from './types';

/**
 * Maximum number of results for autocomplete suggestions
 */
export const PROMETHEUS_QUERY_BUILDER_MAX_RESULTS = 1000;

/**
 * Label width for configuration fields
 */
export const PROM_CONFIG_LABEL_WIDTH = 30;

/**
 * Default series limit for queries
 */
export const DEFAULT_SERIES_LIMIT = 40000;

/**
 * Label key for metric name
 */
export const METRIC_LABEL = '__name__';

/**
 * Suffix for instant query refId
 */
export const InstantQueryRefIdIndex = '-Instant';

/**
 * Default overlap window for incremental queries
 */
export const defaultPrometheusQueryOverlapWindow = '10m';

/**
 * Build the API path with the configured prefix
 * @param prefix - API path prefix
 * @param endpoint - Endpoint name (without leading slash)
 * @returns Full API path
 */
export const buildApiPath = (prefix: string, endpoint: string): string => {
  const cleanPrefix = prefix.endsWith('/') ? prefix.slice(0, -1) : prefix;
  const cleanEndpoint = endpoint.startsWith('/') ? endpoint.slice(1) : endpoint;
  return `${cleanPrefix}/${cleanEndpoint}`;
};

// Re-export for convenience
export { DEFAULT_API_PATH_PREFIX };
