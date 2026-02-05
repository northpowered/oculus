import React, { useState, useCallback, useEffect, useMemo } from 'react';
import { css } from '@emotion/css';
import { GrafanaTheme2, SelectableValue } from '@grafana/data';
import {
  useStyles2,
  InlineField,
  InlineFieldRow,
  Select,
  AsyncSelect,
  Button,
  Icon,
  IconButton,
} from '@grafana/ui';
import { OculusMetricsDatasource } from '../datasource';

interface LabelFilter {
  id: string;
  label: string;
  operator: string;
  value: string;
}

interface Props {
  datasource: OculusMetricsDatasource;
  metric?: string;
  filters: LabelFilter[];
  onChange: (filters: LabelFilter[]) => void;
  disabled?: boolean;
}

const operatorOptions: Array<SelectableValue<string>> = [
  { label: '=', value: '=', description: 'Equals' },
  { label: '!=', value: '!=', description: 'Not equals' },
  { label: '=~', value: '=~', description: 'Regex match' },
  { label: '!~', value: '!~', description: 'Regex not match' },
];

/**
 * Label filter row component
 */
function LabelFilterRow({
  filter,
  labelOptions,
  onLabelChange,
  onOperatorChange,
  onValueChange,
  onRemove,
  loadLabelValues,
  disabled,
}: {
  filter: LabelFilter;
  labelOptions: Array<SelectableValue<string>>;
  onLabelChange: (value: string) => void;
  onOperatorChange: (value: string) => void;
  onValueChange: (value: string) => void;
  onRemove: () => void;
  loadLabelValues: (label: string) => Promise<Array<SelectableValue<string>>>;
  disabled?: boolean;
}) {
  const styles = useStyles2(getFilterRowStyles);

  const handleLabelSelect = useCallback(
    (option: SelectableValue<string>) => {
      if (option?.value) {
        onLabelChange(option.value);
      }
    },
    [onLabelChange]
  );

  const handleOperatorSelect = useCallback(
    (option: SelectableValue<string>) => {
      if (option?.value) {
        onOperatorChange(option.value);
      }
    },
    [onOperatorChange]
  );

  const handleValueSelect = useCallback(
    (option: SelectableValue<string>) => {
      onValueChange(option?.value ?? '');
    },
    [onValueChange]
  );

  const loadValues = useCallback(
    async (inputValue: string): Promise<Array<SelectableValue<string>>> => {
      if (!filter.label) {
        return [];
      }
      const values = await loadLabelValues(filter.label);
      if (!inputValue) {
        return values.slice(0, 100);
      }
      const lowerInput = inputValue.toLowerCase();
      return values
        .filter((v) => v.label?.toLowerCase().includes(lowerInput))
        .slice(0, 100);
    },
    [filter.label, loadLabelValues]
  );

  return (
    <div className={styles.row}>
      <Select
        value={labelOptions.find((o) => o.value === filter.label) || { label: filter.label, value: filter.label }}
        options={labelOptions}
        onChange={handleLabelSelect}
        placeholder="Label"
        width={20}
        isDisabled={disabled}
        isClearable={false}
      />
      <Select
        value={operatorOptions.find((o) => o.value === filter.operator)}
        options={operatorOptions}
        onChange={handleOperatorSelect}
        width={8}
        isDisabled={disabled}
        isClearable={false}
      />
      <AsyncSelect
        key={filter.label} // Reset when label changes
        value={filter.value ? { label: filter.value, value: filter.value } : null}
        loadOptions={loadValues}
        defaultOptions
        onChange={handleValueSelect}
        placeholder="Value"
        width={24}
        isDisabled={disabled || !filter.label}
        isClearable
        allowCustomValue
        createOptionPosition="first"
        formatCreateLabel={(input) => `Use: ${input}`}
      />
      <IconButton
        name="times"
        onClick={onRemove}
        tooltip="Remove filter"
        disabled={disabled}
        size="md"
      />
    </div>
  );
}

/**
 * Label filters component
 */
export function LabelFilters({ datasource, metric, filters, onChange, disabled }: Props) {
  const styles = useStyles2(getStyles);
  const [labelNames, setLabelNames] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  // Load label names
  useEffect(() => {
    if (!datasource.disableMetricsLookup) {
      loadLabelNames();
    }
  }, [datasource, metric]);

  const loadLabelNames = useCallback(async () => {
    setIsLoading(true);
    try {
      const query = metric ? `label_names(${metric})` : 'label_names()';
      const result = await datasource.metricFindQuery(query);
      const names = result.map((r) => r.text).filter((n) => n !== '__name__');
      setLabelNames(names);
    } catch (error) {
      console.error('Failed to load label names:', error);
    } finally {
      setIsLoading(false);
    }
  }, [datasource, metric]);

  const labelOptions: Array<SelectableValue<string>> = useMemo(() => {
    return labelNames.map((name) => ({ label: name, value: name }));
  }, [labelNames]);

  const loadLabelValues = useCallback(
    async (label: string): Promise<Array<SelectableValue<string>>> => {
      try {
        const query = metric
          ? `label_values(${metric}, ${label})`
          : `label_values(${label})`;
        const result = await datasource.metricFindQuery(query);
        return result.map((r) => ({ label: r.text, value: r.text }));
      } catch (error) {
        console.error('Failed to load label values:', error);
        return [];
      }
    },
    [datasource, metric]
  );

  const addFilter = useCallback(() => {
    const newFilter: LabelFilter = {
      id: `filter-${Date.now()}`,
      label: '',
      operator: '=',
      value: '',
    };
    onChange([...filters, newFilter]);
  }, [filters, onChange]);

  const updateFilter = useCallback(
    (id: string, updates: Partial<LabelFilter>) => {
      onChange(
        filters.map((f) => (f.id === id ? { ...f, ...updates } : f))
      );
    },
    [filters, onChange]
  );

  const removeFilter = useCallback(
    (id: string) => {
      onChange(filters.filter((f) => f.id !== id));
    },
    [filters, onChange]
  );

  return (
    <div className={styles.wrapper}>
      <div className={styles.header}>
        <span className={styles.title}>Label filters</span>
        <Button
          variant="secondary"
          size="sm"
          onClick={addFilter}
          disabled={disabled || datasource.disableMetricsLookup}
          icon="plus"
        >
          Add filter
        </Button>
      </div>

      {filters.length > 0 && (
        <div className={styles.filters}>
          {filters.map((filter) => (
            <LabelFilterRow
              key={filter.id}
              filter={filter}
              labelOptions={labelOptions}
              onLabelChange={(label) => updateFilter(filter.id, { label, value: '' })}
              onOperatorChange={(operator) => updateFilter(filter.id, { operator })}
              onValueChange={(value) => updateFilter(filter.id, { value })}
              onRemove={() => removeFilter(filter.id)}
              loadLabelValues={loadLabelValues}
              disabled={disabled}
            />
          ))}
        </div>
      )}

      {filters.length === 0 && (
        <div className={styles.empty}>
          No label filters. Click "Add filter" to add one.
        </div>
      )}
    </div>
  );
}

const getStyles = (theme: GrafanaTheme2) => ({
  wrapper: css`
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 8px;
    background: ${theme.colors.background.secondary};
    border-radius: ${theme.shape.radius.default};
  `,
  header: css`
    display: flex;
    justify-content: space-between;
    align-items: center;
  `,
  title: css`
    font-size: ${theme.typography.bodySmall.fontSize};
    font-weight: ${theme.typography.fontWeightMedium};
    color: ${theme.colors.text.secondary};
  `,
  filters: css`
    display: flex;
    flex-direction: column;
    gap: 4px;
  `,
  empty: css`
    font-size: ${theme.typography.bodySmall.fontSize};
    color: ${theme.colors.text.disabled};
    font-style: italic;
    padding: 8px 0;
  `,
});

const getFilterRowStyles = (theme: GrafanaTheme2) => ({
  row: css`
    display: flex;
    align-items: center;
    gap: 4px;
  `,
});
