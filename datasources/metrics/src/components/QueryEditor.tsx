import React, { ChangeEvent, useCallback, useState, useMemo, useEffect } from 'react';
import { css } from '@emotion/css';
import { GrafanaTheme2, SelectableValue, QueryEditorProps } from '@grafana/data';
import {
  InlineField,
  InlineFieldRow,
  Input,
  RadioButtonGroup,
  InlineSwitch,
  useStyles2,
  Button,
  Collapse,
  Alert,
} from '@grafana/ui';

import { OculusMetricsDatasource } from '../datasource';
import { PromQuery, PromOptions, QueryEditorMode } from '../types';
import { PromQueryField } from './PromQueryField';
import { MetricSelect } from './MetricSelect';
import { LabelFilters } from './LabelFilters';

type Props = QueryEditorProps<OculusMetricsDatasource, PromQuery, PromOptions>;

interface LabelFilter {
  id: string;
  label: string;
  operator: string;
  value: string;
}

const queryTypeOptions: Array<SelectableValue<'range' | 'instant' | 'both'>> = [
  { value: 'range', label: 'Range', description: 'Run query over a time range' },
  { value: 'instant', label: 'Instant', description: 'Run query at a single point in time' },
  { value: 'both', label: 'Both', description: 'Run both range and instant queries' },
];

const editorModeOptions: Array<SelectableValue<QueryEditorMode>> = [
  { value: QueryEditorMode.Builder, label: 'Builder' },
  { value: QueryEditorMode.Code, label: 'Code' },
];

/**
 * Build PromQL expression from metric and filters
 */
function buildExpression(metric: string, filters: LabelFilter[]): string {
  if (!metric) return '';

  const validFilters = filters.filter((f) => f.label && f.value);
  if (validFilters.length === 0) {
    return metric;
  }

  const labelSelector = validFilters
    .map((f) => {
      const value = f.operator.includes('~') ? f.value : `"${f.value}"`;
      return `${f.label}${f.operator}${value}`;
    })
    .join(', ');

  return `${metric}{${labelSelector}}`;
}

/**
 * Parse PromQL expression to extract metric and filters
 */
function parseExpression(expr: string): { metric: string; filters: LabelFilter[] } {
  if (!expr) {
    return { metric: '', filters: [] };
  }

  // Simple regex to extract metric and label selectors
  const match = expr.match(/^([a-zA-Z_:][a-zA-Z0-9_:]*)?(?:\{([^}]*)\})?/);
  if (!match) {
    return { metric: expr, filters: [] };
  }

  const metric = match[1] || '';
  const labelStr = match[2] || '';

  if (!labelStr) {
    return { metric, filters: [] };
  }

  // Parse label selectors
  const filters: LabelFilter[] = [];
  const labelRegex = /([a-zA-Z_][a-zA-Z0-9_]*)\s*(=~?|!~?|!=)\s*"([^"]*)"/g;
  let labelMatch;

  while ((labelMatch = labelRegex.exec(labelStr)) !== null) {
    filters.push({
      id: `filter-${Date.now()}-${filters.length}`,
      label: labelMatch[1],
      operator: labelMatch[2],
      value: labelMatch[3],
    });
  }

  return { metric, filters };
}

export function QueryEditor(props: Props) {
  const { query, onChange, onRunQuery, datasource } = props;
  const styles = useStyles2(getStyles);

  // Editor mode state
  const [editorMode, setEditorMode] = useState<QueryEditorMode>(
    query.editorMode || datasource.defaultEditor || QueryEditorMode.Code
  );

  // Builder state
  const [selectedMetric, setSelectedMetric] = useState('');
  const [labelFilters, setLabelFilters] = useState<LabelFilter[]>([]);
  const [optionsOpen, setOptionsOpen] = useState(false);

  // Sync builder state from expression when switching to builder mode
  useEffect(() => {
    if (editorMode === QueryEditorMode.Builder && query.expr) {
      const { metric, filters } = parseExpression(query.expr);
      setSelectedMetric(metric);
      setLabelFilters(filters);
    }
  }, [editorMode]);

  // Handle editor mode change
  const handleEditorModeChange = useCallback(
    (mode: QueryEditorMode) => {
      setEditorMode(mode);
      onChange({ ...query, editorMode: mode });
    },
    [query, onChange]
  );

  // Handle expression change (code mode)
  const handleExprChange = useCallback(
    (expr: string) => {
      onChange({ ...query, expr });
    },
    [query, onChange]
  );

  // Handle metric selection (builder mode)
  const handleMetricChange = useCallback(
    (metric: string) => {
      setSelectedMetric(metric);
      const expr = buildExpression(metric, labelFilters);
      onChange({ ...query, expr });
    },
    [query, onChange, labelFilters]
  );

  // Handle label filters change (builder mode)
  const handleFiltersChange = useCallback(
    (filters: LabelFilter[]) => {
      setLabelFilters(filters);
      const expr = buildExpression(selectedMetric, filters);
      onChange({ ...query, expr });
    },
    [query, onChange, selectedMetric]
  );

  // Query type handlers
  const onQueryTypeChange = useCallback(
    (value: 'range' | 'instant' | 'both') => {
      switch (value) {
        case 'range':
          onChange({ ...query, range: true, instant: false });
          break;
        case 'instant':
          onChange({ ...query, range: false, instant: true });
          break;
        case 'both':
          onChange({ ...query, range: true, instant: true });
          break;
      }
      onRunQuery();
    },
    [onChange, onRunQuery, query]
  );

  const getQueryType = (): 'range' | 'instant' | 'both' => {
    if (query.range && query.instant) return 'both';
    if (query.instant) return 'instant';
    return 'range';
  };

  // Legend format handler
  const onLegendFormatChange = useCallback(
    (event: ChangeEvent<HTMLInputElement>) => {
      onChange({ ...query, legendFormat: event.target.value });
    },
    [onChange, query]
  );

  // Min step handler
  const onIntervalChange = useCallback(
    (event: ChangeEvent<HTMLInputElement>) => {
      onChange({ ...query, interval: event.target.value });
    },
    [onChange, query]
  );

  // Exemplars handler
  const onExemplarChange = useCallback(
    (event: ChangeEvent<HTMLInputElement>) => {
      onChange({ ...query, exemplar: event.target.checked });
      onRunQuery();
    },
    [onChange, onRunQuery, query]
  );

  return (
    <div className={styles.wrapper}>
      {/* Editor Mode Toggle */}
      <div className={styles.editorHeader}>
        <RadioButtonGroup
          options={editorModeOptions}
          value={editorMode}
          onChange={handleEditorModeChange}
          size="sm"
        />
      </div>

      {/* Builder Mode */}
      {editorMode === QueryEditorMode.Builder && (
        <div className={styles.builderWrapper}>
          {datasource.disableMetricsLookup && (
            <Alert title="Metrics lookup disabled" severity="info">
              Metric and label lookup is disabled in datasource settings. Use Code mode for manual query entry.
            </Alert>
          )}

          <MetricSelect
            datasource={datasource}
            value={selectedMetric}
            onChange={handleMetricChange}
            disabled={datasource.disableMetricsLookup}
          />

          <LabelFilters
            datasource={datasource}
            metric={selectedMetric}
            filters={labelFilters}
            onChange={handleFiltersChange}
            disabled={datasource.disableMetricsLookup}
          />

          {/* Show generated expression */}
          {query.expr && (
            <div className={styles.generatedExpr}>
              <span className={styles.generatedExprLabel}>Generated expression:</span>
              <code className={styles.generatedExprCode}>{query.expr}</code>
            </div>
          )}
        </div>
      )}

      {/* Code Mode */}
      {editorMode === QueryEditorMode.Code && (
        <div className={styles.codeWrapper}>
          <PromQueryField
            query={query.expr ?? ''}
            onChange={handleExprChange}
            onRunQuery={onRunQuery}
            placeholder="Enter a PromQL query..."
          />
        </div>
      )}

      {/* Query Options */}
      <Collapse
        label="Options"
        isOpen={optionsOpen}
        onToggle={() => setOptionsOpen(!optionsOpen)}
        collapsible
      >
        <div className={styles.optionsWrapper}>
          <InlineFieldRow>
            <InlineField label="Type" labelWidth={10}>
              <RadioButtonGroup
                options={queryTypeOptions}
                value={getQueryType()}
                onChange={onQueryTypeChange}
                size="sm"
              />
            </InlineField>
          </InlineFieldRow>

          <InlineFieldRow>
            <InlineField
              label="Legend"
              labelWidth={10}
              tooltip="Controls the name of the time series. Use {{label}} to include labels in the legend."
            >
              <Input
                value={query.legendFormat ?? ''}
                onChange={onLegendFormatChange}
                placeholder="Auto"
                width={24}
              />
            </InlineField>

            <InlineField
              label="Min step"
              labelWidth={10}
              tooltip="An additional lower limit for the step parameter."
            >
              <Input
                value={query.interval ?? ''}
                onChange={onIntervalChange}
                placeholder="auto"
                width={12}
              />
            </InlineField>

            <InlineField label="Exemplars" labelWidth={10}>
              <InlineSwitch
                value={query.exemplar ?? false}
                onChange={onExemplarChange}
              />
            </InlineField>
          </InlineFieldRow>
        </div>
      </Collapse>

      {/* Run Query Button */}
      <div className={styles.actions}>
        <Button variant="primary" size="sm" onClick={onRunQuery}>
          Run query
        </Button>
      </div>
    </div>
  );
}

const getStyles = (theme: GrafanaTheme2) => ({
  wrapper: css`
    display: flex;
    flex-direction: column;
    gap: 8px;
  `,
  editorHeader: css`
    display: flex;
    justify-content: flex-end;
    margin-bottom: 4px;
  `,
  builderWrapper: css`
    display: flex;
    flex-direction: column;
    gap: 12px;
  `,
  codeWrapper: css`
    border: 1px solid ${theme.colors.border.weak};
    border-radius: ${theme.shape.radius.default};
    overflow: hidden;
  `,
  optionsWrapper: css`
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 8px 0;
  `,
  actions: css`
    display: flex;
    justify-content: flex-end;
    margin-top: 8px;
  `,
  generatedExpr: css`
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 8px;
    background: ${theme.colors.background.canvas};
    border-radius: ${theme.shape.radius.default};
    border: 1px solid ${theme.colors.border.weak};
  `,
  generatedExprLabel: css`
    font-size: ${theme.typography.bodySmall.fontSize};
    color: ${theme.colors.text.secondary};
  `,
  generatedExprCode: css`
    font-family: ${theme.typography.fontFamilyMonospace};
    font-size: ${theme.typography.bodySmall.fontSize};
    color: ${theme.colors.text.primary};
    word-break: break-all;
  `,
});
