import React, { ChangeEvent, useCallback } from 'react';
import {
  DataSourcePluginOptionsEditorProps,
  SelectableValue,
} from '@grafana/data';
import {
  Alert,
  DataSourceHttpSettings,
  InlineField,
  InlineSwitch,
  Input,
  Select,
  FieldSet,
  InlineFieldRow,
} from '@grafana/ui';

import {
  PromOptions,
  PromApplication,
  PrometheusCacheLevel,
  QueryEditorMode,
  DEFAULT_API_PATH_PREFIX,
} from '../types';

type Props = DataSourcePluginOptionsEditorProps<PromOptions>;

const PROM_CONFIG_LABEL_WIDTH = 30;

// Prometheus type options
const prometheusTypeOptions: Array<SelectableValue<PromApplication>> = [
  { value: PromApplication.Prometheus, label: 'Prometheus' },
  { value: PromApplication.Mimir, label: 'Mimir' },
  { value: PromApplication.Cortex, label: 'Cortex' },
  { value: PromApplication.Thanos, label: 'Thanos' },
];

// Cache level options
const cacheLevelOptions: Array<SelectableValue<PrometheusCacheLevel>> = [
  { value: PrometheusCacheLevel.None, label: 'None' },
  { value: PrometheusCacheLevel.Low, label: 'Low', description: 'Cache metadata queries for 1 minute' },
  { value: PrometheusCacheLevel.Medium, label: 'Medium', description: 'Cache metadata queries for 5 minutes' },
  { value: PrometheusCacheLevel.High, label: 'High', description: 'Cache metadata queries for 10 minutes' },
];

// Default editor mode options
const defaultEditorModeOptions: Array<SelectableValue<QueryEditorMode>> = [
  { value: QueryEditorMode.Builder, label: 'Builder' },
  { value: QueryEditorMode.Code, label: 'Code' },
];

// HTTP method options
const httpMethodOptions: Array<SelectableValue<string>> = [
  { value: 'POST', label: 'POST' },
  { value: 'GET', label: 'GET' },
];

export function ConfigEditor(props: Props) {
  const { options, onOptionsChange } = props;
  const { jsonData } = options;

  // Helper to update jsonData field
  const onJsonDataChange = useCallback(
    <K extends keyof PromOptions>(key: K, value: PromOptions[K]) => {
      onOptionsChange({
        ...options,
        jsonData: {
          ...jsonData,
          [key]: value,
        },
      });
    },
    [options, jsonData, onOptionsChange]
  );

  // Input change handler
  const onInputChange = useCallback(
    (key: keyof PromOptions) => (event: ChangeEvent<HTMLInputElement>) => {
      onJsonDataChange(key, event.target.value);
    },
    [onJsonDataChange]
  );

  // Select change handler
  const onSelectChange = useCallback(
    <T,>(key: keyof PromOptions) => (option: SelectableValue<T>) => {
      onJsonDataChange(key, option.value as any);
    },
    [onJsonDataChange]
  );

  // Switch change handler
  const onSwitchChange = useCallback(
    (key: keyof PromOptions) => (event: ChangeEvent<HTMLInputElement>) => {
      onJsonDataChange(key, event.target.checked);
    },
    [onJsonDataChange]
  );

  return (
    <>
      <Alert title="Oculus Metrics Datasource" severity="info">
        This is a Prometheus-compatible datasource designed for the Oculus Gateway unified API.
        Configure the Server URL to point to your Oculus Gateway or Prometheus-compatible endpoint.
      </Alert>

      {/* Standard HTTP Settings - This is the main connection settings block */}
      <DataSourceHttpSettings
        defaultUrl="http://gateway:8080"
        dataSourceConfig={options}
        onChange={onOptionsChange}
        showAccessOptions={true}
        showForwardOAuthIdentityOption={true}
        sigV4AuthToggleEnabled={false}
        secureSocksDSProxyEnabled={false}
      />

      {/* Oculus Gateway Specific Settings */}
      <FieldSet label="Oculus Gateway Settings">
        <InlineField
          label="API Path Prefix"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Custom path prefix for API endpoints. Default is /api/v1/metrics for Oculus Gateway unified API. Use /api/v1 for standard Prometheus."
        >
          <Input
            value={jsonData.apiPathPrefix ?? DEFAULT_API_PATH_PREFIX}
            onChange={onInputChange('apiPathPrefix')}
            placeholder={DEFAULT_API_PATH_PREFIX}
            width={40}
          />
        </InlineField>
      </FieldSet>

      {/* Prometheus type and version */}
      <FieldSet label="Prometheus type and version">
        <InlineFieldRow>
          <InlineField
            label="Prometheus type"
            labelWidth={PROM_CONFIG_LABEL_WIDTH}
            tooltip="Set this to the type of your Prometheus-compatible database. This enables version-specific features and optimizations."
          >
            <Select
              aria-label="Prometheus type"
              options={prometheusTypeOptions}
              value={prometheusTypeOptions.find((o) => o.value === jsonData.prometheusType)}
              onChange={onSelectChange('prometheusType')}
              width={20}
              isClearable
              placeholder="Auto-detect (default)"
            />
          </InlineField>

          <InlineField
            label="Version"
            tooltip="The version of your Prometheus-compatible server. This enables version-specific features."
          >
            <Input
              value={jsonData.prometheusVersion ?? ''}
              onChange={onInputChange('prometheusVersion')}
              placeholder="e.g., 2.44.0"
              width={20}
            />
          </InlineField>
        </InlineFieldRow>
      </FieldSet>

      {/* Interval behaviour */}
      <FieldSet label="Interval behaviour">
        <InlineField
          label="Scrape interval"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Set this to the typical scrape and evaluation interval configured in Prometheus. Defaults to 15s."
        >
          <Input
            value={jsonData.timeInterval ?? ''}
            onChange={onInputChange('timeInterval')}
            placeholder="15s"
            width={20}
          />
        </InlineField>
      </FieldSet>

      {/* Query behaviour */}
      <FieldSet label="Query behaviour">
        <InlineField
          label="Query timeout"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Set the Prometheus query timeout."
        >
          <Input
            value={jsonData.queryTimeout ?? ''}
            onChange={onInputChange('queryTimeout')}
            placeholder="60s"
            width={20}
          />
        </InlineField>

        <InlineField
          label="HTTP method"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="You can use either POST or GET HTTP method to query Prometheus. POST is recommended as it allows bigger queries."
        >
          <Select
            aria-label="HTTP method"
            options={httpMethodOptions}
            value={httpMethodOptions.find((o) => o.value === (jsonData.httpMethod ?? 'POST'))}
            onChange={onSelectChange('httpMethod')}
            width={20}
          />
        </InlineField>

        <InlineField
          label="Custom query parameters"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Add custom parameters to all Prometheus queries. For example: timeout=10"
        >
          <Input
            value={jsonData.customQueryParameters ?? ''}
            onChange={onInputChange('customQueryParameters')}
            placeholder="param1=value1&param2=value2"
            width={40}
          />
        </InlineField>

        <InlineField
          label="Default editor"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="The default query editor mode."
        >
          <Select
            aria-label="Default editor"
            options={defaultEditorModeOptions}
            value={defaultEditorModeOptions.find((o) => o.value === (jsonData.defaultEditor ?? QueryEditorMode.Builder))}
            onChange={onSelectChange('defaultEditor')}
            width={20}
          />
        </InlineField>
      </FieldSet>

      {/* Performance */}
      <FieldSet label="Performance">
        <InlineField
          label="Disable metrics lookup"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Disables metric name and label lookups which can slow down the editor."
        >
          <InlineSwitch
            value={jsonData.disableMetricsLookup ?? false}
            onChange={onSwitchChange('disableMetricsLookup')}
          />
        </InlineField>

        <InlineField
          label="Disable recording rules"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Disables loading recording rules for query builder."
        >
          <InlineSwitch
            value={jsonData.disableRecordingRules ?? false}
            onChange={onSwitchChange('disableRecordingRules')}
          />
        </InlineField>

        <InlineField
          label="Cache level"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Sets the browser cache time for metadata requests such as label names and values. Higher cache levels reduce API calls but may return stale data."
        >
          <Select
            aria-label="Cache level"
            options={cacheLevelOptions}
            value={cacheLevelOptions.find((o) => o.value === (jsonData.cacheLevel ?? PrometheusCacheLevel.Low))}
            onChange={onSelectChange('cacheLevel')}
            width={20}
          />
        </InlineField>

        <InlineField
          label="Incremental querying"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Enables incremental querying. Only query for the time range that has not yet been queried and join with the cached results."
        >
          <InlineSwitch
            value={jsonData.incrementalQuerying ?? false}
            onChange={onSwitchChange('incrementalQuerying')}
          />
        </InlineField>

        {jsonData.incrementalQuerying && (
          <InlineField
            label="Query overlap window"
            labelWidth={PROM_CONFIG_LABEL_WIDTH}
            tooltip="Sets the overlap window for incremental querying. This ensures data is fetched for a portion of time overlapping with the previously queried data."
          >
            <Input
              value={jsonData.incrementalQueryOverlapWindow ?? ''}
              onChange={onInputChange('incrementalQueryOverlapWindow')}
              placeholder="10m"
              width={20}
            />
          </InlineField>
        )}
      </FieldSet>

      {/* Other settings */}
      <FieldSet label="Other settings">
        <InlineField
          label="Series limit"
          labelWidth={PROM_CONFIG_LABEL_WIDTH}
          tooltip="Limit the maximum number of series to fetch. Set to 0 for no limit."
        >
          <Input
            type="number"
            value={jsonData.seriesLimit ?? ''}
            onChange={(e: ChangeEvent<HTMLInputElement>) => {
              const val = e.target.value;
              onJsonDataChange('seriesLimit', val ? parseInt(val, 10) : undefined);
            }}
            placeholder="No limit"
            width={20}
          />
        </InlineField>
      </FieldSet>
    </>
  );
}
