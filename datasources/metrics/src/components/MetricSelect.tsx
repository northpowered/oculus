import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { css } from '@emotion/css';
import { GrafanaTheme2, SelectableValue } from '@grafana/data';
import { AsyncSelect, useStyles2, InlineField, Button, Icon } from '@grafana/ui';
import { OculusMetricsDatasource } from '../datasource';

interface Props {
  datasource: OculusMetricsDatasource;
  value?: string;
  onChange: (metric: string) => void;
  disabled?: boolean;
}

/**
 * Metric selector with async search
 */
export function MetricSelect({ datasource, value, onChange, disabled }: Props) {
  const styles = useStyles2(getStyles);
  const [metrics, setMetrics] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  // Load initial metrics
  useEffect(() => {
    if (!datasource.disableMetricsLookup) {
      loadMetrics();
    }
  }, [datasource]);

  const loadMetrics = useCallback(async () => {
    setIsLoading(true);
    try {
      const result = await datasource.metricFindQuery('label_values(__name__)');
      const metricNames = result.map((r) => r.text);
      setMetrics(metricNames);
    } catch (error) {
      console.error('Failed to load metrics:', error);
    } finally {
      setIsLoading(false);
    }
  }, [datasource]);

  // Convert to selectable options
  const options: Array<SelectableValue<string>> = useMemo(() => {
    return metrics.map((m) => ({ label: m, value: m }));
  }, [metrics]);

  // Filter options based on input
  const loadOptions = useCallback(
    async (inputValue: string): Promise<Array<SelectableValue<string>>> => {
      if (!inputValue) {
        return options.slice(0, 100); // Return first 100 by default
      }

      const lowerInput = inputValue.toLowerCase();
      return options
        .filter((opt) => opt.label?.toLowerCase().includes(lowerInput))
        .slice(0, 100);
    },
    [options]
  );

  const handleChange = useCallback(
    (selected: SelectableValue<string>) => {
      if (selected?.value) {
        onChange(selected.value);
      }
    },
    [onChange]
  );

  const selectedValue = useMemo(() => {
    if (!value) return null;
    return { label: value, value };
  }, [value]);

  return (
    <div className={styles.wrapper}>
      <InlineField
        label="Metric"
        labelWidth={10}
        tooltip="Select a metric to query"
        grow
      >
        <AsyncSelect
          value={selectedValue}
          loadOptions={loadOptions}
          defaultOptions={options.slice(0, 100)}
          onChange={handleChange}
          isLoading={isLoading}
          isClearable
          placeholder="Select metric..."
          noOptionsMessage="No metrics found"
          isDisabled={disabled || datasource.disableMetricsLookup}
          width={40}
        />
      </InlineField>
      <Button
        variant="secondary"
        size="sm"
        onClick={loadMetrics}
        disabled={isLoading || datasource.disableMetricsLookup}
        title="Refresh metrics list"
        className={styles.refreshButton}
      >
        <Icon name={isLoading ? 'spinner' : 'sync'} />
      </Button>
    </div>
  );
}

const getStyles = (theme: GrafanaTheme2) => ({
  wrapper: css`
    display: flex;
    align-items: flex-start;
    gap: 4px;
  `,
  refreshButton: css`
    margin-top: 2px;
  `,
});
