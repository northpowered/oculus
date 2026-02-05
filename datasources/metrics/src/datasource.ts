import {
  CoreApp,
  DataQueryRequest,
  DataQueryResponse,
  DataSourceApi,
  DataSourceInstanceSettings,
  FieldType,
  MutableDataFrame,
  ScopedVars,
  dateTime,
  TimeRange,
  MetricFindValue,
  AnnotationEvent,
  AnnotationQueryRequest,
  LoadingState,
} from '@grafana/data';
import { getBackendSrv, getTemplateSrv } from '@grafana/runtime';
import { Observable, of, lastValueFrom, from } from 'rxjs';
import { map, catchError } from 'rxjs/operators';

import {
  PromQuery,
  PromOptions,
  DEFAULT_API_PATH_PREFIX,
  PromResponse,
  PromMatrixData,
  PromVectorData,
  PromMetric,
  PromValue,
  PromLabelsResponse,
  PromSeriesResponse,
  PromMetadataResponse,
  PromMetricsMetadata,
  PromVariableQuery,
  PromVariableQueryType,
  QueryEditorMode,
} from './types';

/**
 * Oculus Metrics Datasource
 * 
 * A Prometheus-compatible datasource for the Oculus Gateway unified API.
 * This is a frontend-only datasource that uses Grafana's built-in proxy
 * to communicate with the backend.
 */
export class OculusMetricsDatasource extends DataSourceApi<PromQuery, PromOptions> {
  type: string;
  url: string;
  apiPathPrefix: string;
  httpMethod: string;
  customQueryParameters: string;
  timeInterval: string;
  queryTimeout: string;
  disableMetricsLookup: boolean;
  disableRecordingRules: boolean;
  cacheLevel: string;
  defaultEditor: QueryEditorMode;

  // Language provider cache
  private metricsMetadata: PromMetricsMetadata = {};
  private labelNames: string[] = [];
  private labelNamesCache: Map<string, string[]> = new Map();

  constructor(instanceSettings: DataSourceInstanceSettings<PromOptions>) {
    super(instanceSettings);

    this.type = 'prometheus';
    this.url = instanceSettings.url ?? '';
    this.apiPathPrefix = instanceSettings.jsonData.apiPathPrefix ?? DEFAULT_API_PATH_PREFIX;
    this.httpMethod = instanceSettings.jsonData.httpMethod ?? 'POST';
    this.customQueryParameters = instanceSettings.jsonData.customQueryParameters ?? '';
    this.timeInterval = instanceSettings.jsonData.timeInterval ?? '15s';
    this.queryTimeout = instanceSettings.jsonData.queryTimeout ?? '60s';
    this.disableMetricsLookup = instanceSettings.jsonData.disableMetricsLookup ?? false;
    this.disableRecordingRules = instanceSettings.jsonData.disableRecordingRules ?? false;
    this.cacheLevel = instanceSettings.jsonData.cacheLevel ?? 'Low';
    this.defaultEditor = instanceSettings.jsonData.defaultEditor ?? QueryEditorMode.Builder;

    // Set default annotations support
    this.annotations = {
      QueryEditor: undefined, // Use default
    };
  }

  /**
   * Build the full API URL with the configurable path prefix
   */
  private buildApiUrl(endpoint: string): string {
    // Ensure endpoint starts with /
    const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
    
    // Remove leading slash from apiPathPrefix if present for clean joining
    const prefix = this.apiPathPrefix.replace(/^\/+/, '').replace(/\/+$/, '');
    
    // Build the full URL through Grafana's proxy
    const fullPath = `${this.url}/${prefix}${cleanEndpoint}`;
    
    return fullPath;
  }

  /**
   * Make an HTTP request through Grafana's backend proxy
   */
  private async request<T>(
    endpoint: string,
    params?: Record<string, string | number | undefined>,
    method?: string
  ): Promise<T> {
    const url = this.buildApiUrl(endpoint);
    const requestMethod = method || this.httpMethod;

    // Build query string
    const queryParams = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          queryParams.set(key, String(value));
        }
      });
    }

    // Add custom query parameters
    if (this.customQueryParameters) {
      const customParams = new URLSearchParams(this.customQueryParameters);
      customParams.forEach((value, key) => {
        queryParams.set(key, value);
      });
    }

    const queryString = queryParams.toString();
    let requestUrl = url;
    let requestData: string | undefined;

    if (requestMethod === 'GET') {
      requestUrl = queryString ? `${url}?${queryString}` : url;
    } else {
      requestData = queryString;
    }

    const response = await lastValueFrom(
      getBackendSrv().fetch<T>({
        url: requestUrl,
        method: requestMethod,
        data: requestData,
        headers: requestMethod === 'POST' ? { 'Content-Type': 'application/x-www-form-urlencoded' } : {},
      })
    );

    return response.data;
  }

  /**
   * Test datasource connection
   */
  async testDatasource(): Promise<{ status: string; message: string }> {
    try {
      // Try to query buildinfo first (for Mimir/Cortex)
      try {
        await this.request<any>('/buildinfo');
        return {
          status: 'success',
          message: 'Successfully connected to Prometheus-compatible API',
        };
      } catch {
        // Fall back to labels endpoint
      }

      // Try labels endpoint
      const response = await this.request<PromLabelsResponse>('/labels');
      
      if (response.status === 'success') {
        return {
          status: 'success',
          message: `Successfully connected. Found ${response.data?.length ?? 0} labels.`,
        };
      }

      return {
        status: 'error',
        message: 'Failed to connect: Invalid response from server',
      };
    } catch (error: any) {
      console.error('Connection test failed:', error);
      return {
        status: 'error',
        message: `Connection failed: ${error.message || error.statusText || 'Unknown error'}`,
      };
    }
  }

  /**
   * Execute queries
   */
  query(request: DataQueryRequest<PromQuery>): Observable<DataQueryResponse> {
    const queries = request.targets.filter((q) => !q.hide && q.expr);

    if (queries.length === 0) {
      return of({ data: [], state: LoadingState.Done });
    }

    const { range } = request;
    const start = Math.floor(range.from.valueOf() / 1000);
    const end = Math.floor(range.to.valueOf() / 1000);

    // Calculate step
    const intervalMs = request.intervalMs || 15000;
    const step = Math.max(Math.floor(intervalMs / 1000), 1);

    // Execute all queries
    const queryPromises = queries.map(async (query) => {
      const expr = this.interpolateString(query.expr, request.scopedVars);
      
      try {
        if (query.instant) {
          return this.executeInstantQuery(expr, end, query);
        } else {
          return this.executeRangeQuery(expr, start, end, step, query);
        }
      } catch (error: any) {
        console.error('Query error:', error);
        return new MutableDataFrame({
          refId: query.refId,
          fields: [],
          meta: {
            custom: { error: error.message },
          },
        });
      }
    });

    return from(Promise.all(queryPromises)).pipe(
      map((results) => ({
        data: results,
        state: LoadingState.Done,
      })),
      catchError((error) => {
        console.error('Query execution error:', error);
        return of({
          data: [],
          state: LoadingState.Error,
          error: { message: error.message || 'Query failed' },
        });
      })
    );
  }

  /**
   * Execute instant query
   */
  private async executeInstantQuery(
    expr: string,
    time: number,
    query: PromQuery
  ): Promise<MutableDataFrame> {
    const response = await this.request<PromResponse>('/query', {
      query: expr,
      time: time,
    });

    return this.transformResponse(response, query);
  }

  /**
   * Execute range query
   */
  private async executeRangeQuery(
    expr: string,
    start: number,
    end: number,
    step: number,
    query: PromQuery
  ): Promise<MutableDataFrame> {
    const response = await this.request<PromResponse>('/query_range', {
      query: expr,
      start: start,
      end: end,
      step: step,
    });

    return this.transformResponse(response, query);
  }

  /**
   * Transform Prometheus response to Grafana DataFrame
   */
  private transformResponse(response: PromResponse, query: PromQuery): MutableDataFrame {
    if (response.status !== 'success' || !response.data) {
      return new MutableDataFrame({
        refId: query.refId,
        fields: [],
        meta: {
          custom: { error: response.error || 'Unknown error' },
        },
      });
    }

    const { resultType, result } = response.data;

    if (resultType === 'matrix') {
      return this.transformMatrixResponse(result as PromMatrixData[], query);
    } else if (resultType === 'vector') {
      return this.transformVectorResponse(result as PromVectorData[], query);
    } else if (resultType === 'scalar') {
      return this.transformScalarResponse(result as PromValue, query);
    }

    return new MutableDataFrame({
      refId: query.refId,
      fields: [],
    });
  }

  /**
   * Transform matrix response (range query result)
   */
  private transformMatrixResponse(
    data: PromMatrixData[],
    query: PromQuery
  ): MutableDataFrame {
    const frame = new MutableDataFrame({
      refId: query.refId,
      fields: [],
    });

    if (data.length === 0) {
      return frame;
    }

    // For each series, create time and value fields
    data.forEach((series, seriesIndex) => {
      const times: number[] = [];
      const values: number[] = [];

      series.values.forEach(([timestamp, value]) => {
        times.push(timestamp * 1000); // Convert to milliseconds
        values.push(parseFloat(value));
      });

      // Generate series name from labels
      const seriesName = this.formatLegend(series.metric, query.legendFormat);

      // Only add time field once
      if (seriesIndex === 0) {
        frame.addField({
          name: 'Time',
          type: FieldType.time,
          values: times,
        });
      }

      // Convert PromMetric to Labels (filter out undefined values)
      const labels: Record<string, string> = {};
      Object.entries(series.metric).forEach(([key, value]) => {
        if (value !== undefined) {
          labels[key] = value;
        }
      });

      frame.addField({
        name: seriesName,
        type: FieldType.number,
        values: values,
        labels: labels,
      });
    });

    return frame;
  }

  /**
   * Transform vector response (instant query result)
   */
  private transformVectorResponse(
    data: PromVectorData[],
    query: PromQuery
  ): MutableDataFrame {
    const frame = new MutableDataFrame({
      refId: query.refId,
      fields: [],
    });

    if (data.length === 0) {
      return frame;
    }

    const times: number[] = [];
    const values: number[] = [];
    const labels: Array<Record<string, string>> = [];

    data.forEach((item) => {
      times.push(item.value[0] * 1000);
      values.push(parseFloat(item.value[1]));
      labels.push(item.metric as Record<string, string>);
    });

    frame.addField({
      name: 'Time',
      type: FieldType.time,
      values: times,
    });

    frame.addField({
      name: 'Value',
      type: FieldType.number,
      values: values,
    });

    // Add label fields
    if (data.length > 0 && data[0].metric) {
      const labelKeys = Object.keys(data[0].metric);
      labelKeys.forEach((key) => {
        frame.addField({
          name: key,
          type: FieldType.string,
          values: labels.map((l) => l[key] || ''),
        });
      });
    }

    return frame;
  }

  /**
   * Transform scalar response
   */
  private transformScalarResponse(data: PromValue, query: PromQuery): MutableDataFrame {
    const frame = new MutableDataFrame({
      refId: query.refId,
      fields: [
        {
          name: 'Time',
          type: FieldType.time,
          values: [data[0] * 1000],
        },
        {
          name: 'Value',
          type: FieldType.number,
          values: [parseFloat(data[1])],
        },
      ],
    });

    return frame;
  }

  /**
   * Format legend based on template
   */
  private formatLegend(metric: PromMetric, legendFormat?: string): string {
    if (!legendFormat || legendFormat === '__auto') {
      // Auto format: use __name__ if available, otherwise join all labels
      if (metric.__name__) {
        const labels = Object.entries(metric)
          .filter(([k]) => k !== '__name__')
          .map(([k, v]) => `${k}="${v}"`)
          .join(', ');
        return labels ? `${metric.__name__}{${labels}}` : metric.__name__;
      }
      return JSON.stringify(metric);
    }

    // Replace template variables like {{label}}
    let result = legendFormat;
    Object.entries(metric).forEach(([key, value]) => {
      result = result.replace(new RegExp(`{{\\s*${key}\\s*}}`, 'g'), value ?? '');
    });

    return result;
  }

  /**
   * Interpolate variables in a string
   */
  interpolateString(value: string, scopedVars?: ScopedVars): string {
    return getTemplateSrv().replace(value, scopedVars);
  }

  /**
   * Support for template variables (metricFindQuery)
   */
  async metricFindQuery(query: string | PromVariableQuery, options?: any): Promise<MetricFindValue[]> {
    if (!query) {
      return [];
    }

    // Handle string queries (legacy)
    if (typeof query === 'string') {
      return this.legacyMetricFindQuery(query, options);
    }

    // Handle structured variable queries
    const variableQuery = query as PromVariableQuery;
    
    switch (variableQuery.qryType) {
      case PromVariableQueryType.LabelNames:
        return this.getLabelNames(variableQuery.match);
      case PromVariableQueryType.LabelValues:
        return this.getLabelValues(variableQuery.label || '', variableQuery.match);
      case PromVariableQueryType.MetricNames:
        return this.getMetricNames(variableQuery.match);
      case PromVariableQueryType.SeriesQuery:
        return this.getSeriesQuery(variableQuery.seriesQuery || '');
      case PromVariableQueryType.ClassicQuery:
        return this.legacyMetricFindQuery(variableQuery.classicQuery || '', options);
      default:
        if (variableQuery.query) {
          return this.legacyMetricFindQuery(variableQuery.query, options);
        }
        return [];
    }
  }

  /**
   * Legacy metric find query for backward compatibility
   */
  private async legacyMetricFindQuery(query: string, options?: any): Promise<MetricFindValue[]> {
    const interpolated = this.interpolateString(query, options?.scopedVars);

    // label_names()
    const labelNamesMatch = interpolated.match(/^label_names\((.*)?\)$/);
    if (labelNamesMatch) {
      return this.getLabelNames(labelNamesMatch[1]);
    }

    // label_values(metric, label) or label_values(label)
    const labelValuesMatch = interpolated.match(/^label_values\((?:(.+),\s*)?(\w+)\)$/);
    if (labelValuesMatch) {
      const metric = labelValuesMatch[1];
      const label = labelValuesMatch[2];
      return this.getLabelValues(label, metric);
    }

    // metrics(regex)
    const metricsMatch = interpolated.match(/^metrics\((.+)?\)$/);
    if (metricsMatch) {
      return this.getMetricNames(metricsMatch[1]);
    }

    // query_result(expr)
    const queryResultMatch = interpolated.match(/^query_result\((.+)\)$/);
    if (queryResultMatch) {
      return this.getQueryResult(queryResultMatch[1]);
    }

    // Default: treat as PromQL expression
    return this.getQueryResult(interpolated);
  }

  /**
   * Get all label names
   */
  private async getLabelNames(match?: string): Promise<MetricFindValue[]> {
    try {
      const params: Record<string, string> = {};
      if (match) {
        params['match[]'] = match;
      }

      const response = await this.request<PromLabelsResponse>('/labels', params);

      if (response.status === 'success' && response.data) {
        return response.data.map((name) => ({ text: name }));
      }
      return [];
    } catch (error) {
      console.error('Failed to get label names:', error);
      return [];
    }
  }

  /**
   * Get label values for a specific label
   */
  private async getLabelValues(label: string, match?: string): Promise<MetricFindValue[]> {
    try {
      const params: Record<string, string> = {};
      if (match) {
        params['match[]'] = match;
      }

      const response = await this.request<PromLabelsResponse>(
        `/label/${encodeURIComponent(label)}/values`,
        params
      );

      if (response.status === 'success' && response.data) {
        return response.data.map((value) => ({ text: value }));
      }
      return [];
    } catch (error) {
      console.error('Failed to get label values:', error);
      return [];
    }
  }

  /**
   * Get metric names
   */
  private async getMetricNames(regex?: string): Promise<MetricFindValue[]> {
    try {
      const response = await this.request<PromLabelsResponse>('/label/__name__/values');

      if (response.status === 'success' && response.data) {
        let metrics = response.data;

        if (regex) {
          const re = new RegExp(regex);
          metrics = metrics.filter((m) => re.test(m));
        }

        return metrics.map((name) => ({ text: name }));
      }
      return [];
    } catch (error) {
      console.error('Failed to get metric names:', error);
      return [];
    }
  }

  /**
   * Get series matching a selector
   */
  private async getSeriesQuery(match: string): Promise<MetricFindValue[]> {
    try {
      const response = await this.request<PromSeriesResponse>('/series', {
        'match[]': match,
      });

      if (response.status === 'success' && response.data) {
        const seen = new Set<string>();
        return response.data
          .map((series) => {
            const name = series.__name__ || JSON.stringify(series);
            if (seen.has(name)) {
              return null;
            }
            seen.add(name);
            return { text: name };
          })
          .filter((v): v is MetricFindValue => v !== null);
      }
      return [];
    } catch (error) {
      console.error('Failed to get series:', error);
      return [];
    }
  }

  /**
   * Execute a query and return results as metric find values
   */
  private async getQueryResult(expr: string): Promise<MetricFindValue[]> {
    try {
      const now = Math.floor(Date.now() / 1000);
      const response = await this.request<PromResponse>('/query', {
        query: expr,
        time: now,
      });

      if (response.status === 'success' && response.data) {
        const results: MetricFindValue[] = [];

        if (response.data.resultType === 'vector') {
          const vectorData = response.data.result as PromVectorData[];
          vectorData.forEach((item) => {
            // Return either the __name__ label or the first value
            const text = item.metric.__name__ || item.value[1];
            results.push({ text, value: text });
          });
        } else if (response.data.resultType === 'scalar') {
          const scalarData = response.data.result as PromValue;
          results.push({ text: scalarData[1], value: scalarData[1] });
        }

        return results;
      }
      return [];
    } catch (error) {
      console.error('Failed to execute query:', error);
      return [];
    }
  }

  /**
   * Get metrics metadata for autocomplete
   */
  async getMetricsMetadata(): Promise<PromMetricsMetadata> {
    if (this.disableMetricsLookup) {
      return {};
    }

    if (Object.keys(this.metricsMetadata).length > 0) {
      return this.metricsMetadata;
    }

    try {
      const response = await this.request<PromMetadataResponse>('/metadata');

      if (response.status === 'success' && response.data) {
        // Convert to simpler format
        const metadata: PromMetricsMetadata = {};
        Object.entries(response.data).forEach(([metric, items]) => {
          if (items.length > 0) {
            metadata[metric] = items[0];
          }
        });
        this.metricsMetadata = metadata;
        return metadata;
      }
      return {};
    } catch (error) {
      console.error('Failed to get metrics metadata:', error);
      return {};
    }
  }

  /**
   * Annotations support
   */
  async annotationQuery(request: AnnotationQueryRequest<PromQuery>): Promise<AnnotationEvent[]> {
    const annotation = request.annotation;
    // Get expr from the annotation - it could be directly on annotation or in a query property
    const expr = (annotation as any).expr || (annotation as any).query?.expr;

    if (!expr) {
      return [];
    }

    const { range } = request;
    const start = Math.floor(range.from.valueOf() / 1000);
    const end = Math.floor(range.to.valueOf() / 1000);
    const step = Math.max(Math.floor((end - start) / 1000), 1);

    try {
      const response = await this.request<PromResponse>('/query_range', {
        query: this.interpolateString(expr),
        start: start,
        end: end,
        step: step,
      });

      if (response.status !== 'success' || !response.data) {
        return [];
      }

      const events: AnnotationEvent[] = [];

      if (response.data.resultType === 'matrix') {
        const data = response.data.result as PromMatrixData[];
        data.forEach((series) => {
          series.values.forEach(([timestamp, value]) => {
            if (parseFloat(value) > 0) {
              events.push({
                time: timestamp * 1000,
                title: annotation.name || series.metric.__name__ || 'Alert',
                text: this.formatLegend(series.metric),
                tags: Object.values(series.metric).filter((v): v is string => !!v),
              });
            }
          });
        });
      }

      return events;
    } catch (error) {
      console.error('Annotation query failed:', error);
      return [];
    }
  }

  /**
   * Get default query for new panels
   */
  getDefaultQuery(app: CoreApp): Partial<PromQuery> {
    return {
      expr: '',
      instant: false,
      range: true,
      legendFormat: '__auto',
      editorMode: this.defaultEditor,
    };
  }
}
