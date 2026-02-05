import { DataSourcePlugin } from '@grafana/data';
import { OculusMetricsDatasource } from './datasource';
import { ConfigEditor } from './configuration/ConfigEditor';
import { QueryEditor } from './components/QueryEditor';
import { PromQuery, PromOptions } from './types';

/**
 * Oculus Metrics Datasource Plugin
 * 
 * A Prometheus-compatible datasource designed for the Oculus Gateway unified API.
 * Supports configurable API path prefix and all standard Prometheus features.
 */
export const plugin = new DataSourcePlugin<OculusMetricsDatasource, PromQuery, PromOptions>(OculusMetricsDatasource)
  .setConfigEditor(ConfigEditor)
  .setQueryEditor(QueryEditor);
