import React, { useCallback, useRef, useEffect } from 'react';
import { css } from '@emotion/css';
import { GrafanaTheme2 } from '@grafana/data';
import { CodeEditor, useStyles2 } from '@grafana/ui';

interface Props {
  query: string;
  onChange: (query: string) => void;
  onRunQuery: () => void;
  placeholder?: string;
  disabled?: boolean;
}

/**
 * PromQL query field with Monaco editor
 */
export function PromQueryField({ query, onChange, onRunQuery, placeholder, disabled }: Props) {
  const styles = useStyles2(getStyles);
  const monacoRef = useRef<any>(null);

  const handleEditorDidMount = useCallback((editor: any, monaco: any) => {
    monacoRef.current = { editor, monaco };

    // Register PromQL language if not already registered
    if (!monaco.languages.getLanguages().some((lang: any) => lang.id === 'promql')) {
      monaco.languages.register({ id: 'promql' });

      // Basic PromQL syntax highlighting
      monaco.languages.setMonarchTokensProvider('promql', {
        keywords: [
          'sum', 'min', 'max', 'avg', 'group', 'stddev', 'stdvar', 'count', 'count_values',
          'bottomk', 'topk', 'quantile', 'rate', 'irate', 'increase', 'delta', 'idelta',
          'histogram_quantile', 'absent', 'absent_over_time', 'ceil', 'changes', 'clamp',
          'clamp_max', 'clamp_min', 'day_of_month', 'day_of_week', 'days_in_month',
          'deriv', 'exp', 'floor', 'hour', 'label_join', 'label_replace', 'ln', 'log2',
          'log10', 'minute', 'month', 'predict_linear', 'resets', 'round', 'scalar',
          'sort', 'sort_desc', 'sqrt', 'time', 'timestamp', 'vector', 'year',
          'avg_over_time', 'min_over_time', 'max_over_time', 'sum_over_time',
          'count_over_time', 'quantile_over_time', 'stddev_over_time', 'stdvar_over_time',
          'last_over_time', 'present_over_time', 'sgn', 'deg', 'rad', 'acos', 'acosh',
          'asin', 'asinh', 'atan', 'atanh', 'cos', 'cosh', 'sin', 'sinh', 'tan', 'tanh',
          'by', 'without', 'on', 'ignoring', 'group_left', 'group_right', 'bool', 'offset',
          'and', 'or', 'unless',
        ],
        operators: ['=', '!=', '=~', '!~', '<', '>', '<=', '>=', '+', '-', '*', '/', '%', '^'],
        symbols: /[=><!~?:&|+\-*\/\^%]+/,

        tokenizer: {
          root: [
            // Comments
            [/#.*$/, 'comment'],

            // Strings
            [/"([^"\\]|\\.)*$/, 'string.invalid'],
            [/'([^'\\]|\\.)*$/, 'string.invalid'],
            [/"/, 'string', '@string_double'],
            [/'/, 'string', '@string_single'],
            [/`/, 'string', '@string_backtick'],

            // Numbers with duration suffix
            [/\d+(\.\d+)?[smhdwy]/, 'number.duration'],
            [/\d+(\.\d+)?([eE][\-+]?\d+)?/, 'number'],

            // Labels
            [/\b__\w+__\b/, 'variable.predefined'],
            [/\{/, 'delimiter.bracket', '@labels'],

            // Keywords and functions
            [
              /[a-zA-Z_]\w*/,
              {
                cases: {
                  '@keywords': 'keyword',
                  '@default': 'identifier',
                },
              },
            ],

            // Operators
            [/@symbols/, { cases: { '@operators': 'operator', '@default': '' } }],

            // Delimiters
            [/[{}()\[\]]/, '@brackets'],
            [/[,]/, 'delimiter'],
          ],

          labels: [
            [/[a-zA-Z_]\w*/, 'variable'],
            [/=~?|!~?/, 'operator'],
            [/"([^"\\]|\\.)*"/, 'string'],
            [/'([^'\\]|\\.)*'/, 'string'],
            [/,/, 'delimiter'],
            [/\}/, 'delimiter.bracket', '@pop'],
          ],

          string_double: [
            [/[^\\"]+/, 'string'],
            [/\\./, 'string.escape'],
            [/"/, 'string', '@pop'],
          ],

          string_single: [
            [/[^\\']+/, 'string'],
            [/\\./, 'string.escape'],
            [/'/, 'string', '@pop'],
          ],

          string_backtick: [
            [/[^\\`]+/, 'string'],
            [/\\./, 'string.escape'],
            [/`/, 'string', '@pop'],
          ],
        },
      });

      // Configure PromQL language
      monaco.languages.setLanguageConfiguration('promql', {
        brackets: [
          ['{', '}'],
          ['[', ']'],
          ['(', ')'],
        ],
        autoClosingPairs: [
          { open: '{', close: '}' },
          { open: '[', close: ']' },
          { open: '(', close: ')' },
          { open: '"', close: '"' },
          { open: "'", close: "'" },
          { open: '`', close: '`' },
        ],
        surroundingPairs: [
          { open: '{', close: '}' },
          { open: '[', close: ']' },
          { open: '(', close: ')' },
          { open: '"', close: '"' },
          { open: "'", close: "'" },
          { open: '`', close: '`' },
        ],
      });
    }

    // Handle Ctrl+Enter / Cmd+Enter to run query
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => {
      onRunQuery();
    });

    // Handle Shift+Enter to run query
    editor.addCommand(monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => {
      onRunQuery();
    });
  }, [onRunQuery]);

  const handleBlur = useCallback(() => {
    onRunQuery();
  }, [onRunQuery]);

  return (
    <div className={styles.wrapper}>
      <CodeEditor
        value={query}
        language="promql"
        onChange={onChange}
        onBlur={handleBlur}
        onEditorDidMount={handleEditorDidMount}
        height="80px"
        showMiniMap={false}
        showLineNumbers={false}
        monacoOptions={{
          fontSize: 14,
          lineHeight: 20,
          wordWrap: 'on',
          minimap: { enabled: false },
          scrollBeyondLastLine: false,
          folding: false,
          lineNumbers: 'off',
          glyphMargin: false,
          lineDecorationsWidth: 0,
          lineNumbersMinChars: 0,
          renderLineHighlight: 'none',
          scrollbar: {
            vertical: 'auto',
            horizontal: 'auto',
            verticalScrollbarSize: 8,
            horizontalScrollbarSize: 8,
          },
          overviewRulerLanes: 0,
          hideCursorInOverviewRuler: true,
          overviewRulerBorder: false,
          contextmenu: true,
          readOnly: disabled,
        }}
      />
      <div className={styles.hint}>
        Press Shift+Enter or Ctrl+Enter to run query
      </div>
    </div>
  );
}

const getStyles = (theme: GrafanaTheme2) => ({
  wrapper: css`
    position: relative;
    width: 100%;
  `,
  hint: css`
    position: absolute;
    bottom: 4px;
    right: 8px;
    font-size: 11px;
    color: ${theme.colors.text.secondary};
    pointer-events: none;
    opacity: 0.7;
  `,
});
