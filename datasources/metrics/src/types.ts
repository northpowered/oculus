import { DataSourceJsonData } from '@grafana/data';
import { DataQuery } from '@grafana/schema';

/**
 * Default API path prefix for Oculus Gateway unified API
 */
export const DEFAULT_API_PATH_PREFIX = '/api/v1/metrics';

/**
 * Prometheus query type - matches official Grafana PromQuery
 */
export interface PromQuery extends DataQuery {
  /** PromQL expression */
  expr: string;
  /** Execute as instant query */
  instant?: boolean;
  /** Execute as range query */
  range?: boolean;
  /** Include exemplars in response */
  exemplar?: boolean;
  /** Query step interval override */
  interval?: string;
  /** Legend format string */
  legendFormat?: string;
  /** Response format */
  format?: string;
  /** UTC offset in seconds */
  utcOffsetSec?: number;
  /** Include refId in values */
  valueWithRefId?: boolean;
  /** Whether showing graph panel */
  showingGraph?: boolean;
  /** Whether showing table panel */
  showingTable?: boolean;
  /** Enable query hints */
  hinting?: boolean;
  /** Full metric name for builder mode */
  fullMetricName?: string;
  /** Editor mode */
  editorMode?: QueryEditorMode;
}

/**
 * Prometheus cache level configuration
 */
export enum PrometheusCacheLevel {
  Low = 'Low',
  Medium = 'Medium',
  High = 'High',
  None = 'None',
}

/**
 * Prometheus application type (flavor)
 */
export enum PromApplication {
  Cortex = 'Cortex',
  Mimir = 'Mimir',
  Prometheus = 'Prometheus',
  Thanos = 'Thanos',
}

/**
 * Query editor mode
 */
export enum QueryEditorMode {
  Builder = 'builder',
  Code = 'code',
}

/**
 * Exemplar trace ID destination configuration
 */
export interface ExemplarTraceIdDestination {
  name: string;
  url?: string;
  urlDisplayLabel?: string;
  datasourceUid?: string;
}

/**
 * Datasource configuration options
 * Extends DataSourceJsonData with Prometheus-specific and Oculus-specific options
 * Matches official Grafana Prometheus datasource options
 */
export interface PromOptions extends DataSourceJsonData {
  /** Custom API path prefix for unified gateway API (default: /api/v1/metrics) */
  apiPathPrefix?: string;

  /** Minimum time interval for queries (scrape interval) */
  timeInterval?: string;

  /** Query timeout in seconds */
  queryTimeout?: string;

  /** HTTP method for queries (GET or POST) */
  httpMethod?: string;

  /** Custom query parameters to add to all requests */
  customQueryParameters?: string;

  /** Disable metric name and label lookups */
  disableMetricsLookup?: boolean;

  /** Exemplar trace ID destinations for correlation */
  exemplarTraceIdDestinations?: ExemplarTraceIdDestination[];

  /** Prometheus flavor (Prometheus, Mimir, Cortex, Thanos) */
  prometheusType?: PromApplication;

  /** Prometheus version string */
  prometheusVersion?: string;

  /** Cache level for label/series queries */
  cacheLevel?: PrometheusCacheLevel;

  /** Default query editor mode */
  defaultEditor?: QueryEditorMode;

  /** Enable incremental querying */
  incrementalQuerying?: boolean;

  /** Time window overlap for incremental queries */
  incrementalQueryOverlapWindow?: string;

  /** Disable loading recording rules */
  disableRecordingRules?: boolean;

  /** Use series endpoint for label queries */
  seriesEndpoint?: boolean;

  /** Maximum number of series to fetch */
  seriesLimit?: number;
}

/**
 * Prometheus query request with additional metadata
 */
export interface PromQueryRequest extends PromQuery {
  step?: number;
  requestId?: string;
  start: number;
  end: number;
  headers?: Record<string, string>;
}

/**
 * Prometheus metrics metadata
 */
export interface PromMetricsMetadataItem {
  type: string;
  help: string;
  unit?: string;
}

export interface PromMetricsMetadata {
  [metric: string]: PromMetricsMetadataItem;
}

/**
 * Prometheus metric value [timestamp, value]
 */
export type PromValue = [number, string];

/**
 * Prometheus metric labels
 */
export interface PromMetric {
  __name__?: string;
  [label: string]: string | undefined;
}

/**
 * Prometheus build info response
 */
export interface PromBuildInfoResponse {
  data: {
    application?: string;
    version: string;
    revision: string;
    features?: {
      ruler_config_api?: 'true' | 'false';
      alertmanager_config_api?: 'true' | 'false';
      query_sharding?: 'true' | 'false';
      federated_rules?: 'true' | 'false';
    };
    [key: string]: unknown;
  };
  status: 'success';
}

/**
 * Legend format mode
 */
export enum LegendFormatMode {
  Auto = '__auto',
  Verbose = '__verbose',
  Custom = '__custom',
}

/**
 * Variable query types
 */
export enum PromVariableQueryType {
  LabelNames,
  LabelValues,
  MetricNames,
  VarQueryResult,
  SeriesQuery,
  ClassicQuery,
}

/**
 * Prometheus variable query
 */
export interface PromVariableQuery extends DataQuery {
  query?: string;
  expr?: string;
  qryType?: PromVariableQueryType;
  label?: string;
  metric?: string;
  varQuery?: string;
  seriesQuery?: string;
  match?: string;
  classicQuery?: string;
}

/**
 * Recording rule information
 */
export interface RuleQueryMapping {
  [ruleName: string]: Array<{
    query: string;
    labels?: Record<string, string>;
  }>;
}

/**
 * Prometheus matrix result
 */
export interface PromMatrixData {
  metric: PromMetric;
  values: PromValue[];
}

/**
 * Prometheus vector result
 */
export interface PromVectorData {
  metric: PromMetric;
  value: PromValue;
}

/**
 * Prometheus scalar result
 */
export type PromScalarData = PromValue;

/**
 * Prometheus string result
 */
export type PromStringData = PromValue;

/**
 * Prometheus query response result types
 */
export type PromData = PromMatrixData[] | PromVectorData[] | PromScalarData | PromStringData;

/**
 * Prometheus API response
 */
export interface PromResponse<T = PromData> {
  status: 'success' | 'error';
  data: {
    resultType: 'matrix' | 'vector' | 'scalar' | 'string';
    result: T;
    stats?: {
      samples?: {
        totalQueryableSamples?: number;
        totalQueryableSamplesPerStep?: number[];
      };
    };
  };
  errorType?: string;
  error?: string;
  warnings?: string[];
}

/**
 * Labels API response
 */
export interface PromLabelsResponse {
  status: 'success' | 'error';
  data: string[];
}

/**
 * Series API response
 */
export interface PromSeriesResponse {
  status: 'success' | 'error';
  data: PromMetric[];
}

/**
 * Metadata API response
 */
export interface PromMetadataResponse {
  status: 'success' | 'error';
  data: Record<string, PromMetricsMetadataItem[]>;
}
