<?php
declare(strict_types=1);

function analysis_result_tables(array $result): array
{
    $sections = [];
    $selected = $result['selected_variables'] ?? null;
    if (!is_array($selected) && !empty($result['variable'])) $selected = [$result['variable']];
    if (!is_array($selected) && !empty($result['numeric_columns'])) $selected = $result['numeric_columns'];
    if (!is_array($selected) && !empty($result['variables'])) $selected = $result['variables'];
    if (is_array($selected) && $selected) {
        $roles = [];
        if (!empty($result['predictor'])) $roles = ['Predictor', 'Outcome'];
        elseif (!empty($result['grouping_variable'])) $roles = ['Numeric outcome', 'Grouping variable'];
        elseif (isset($result['variable'])) $roles = ['Analyzed variable'];
        else $roles = array_map(static fn($i) => 'Variable ' . ($i + 1), array_keys($selected));
        $rows = [];
        foreach (array_values($selected) as $i => $name) $rows[] = [$roles[$i] ?? ('Variable ' . ($i + 1)), (string)$name];
        $sections[] = ['title' => 'Variables analyzed', 'columns' => ['Role', 'Variable'], 'rows' => $rows];
    }

    $table = $result['table'] ?? null;
    if (is_array($table) && $table) {
        $first = reset($table);
        if (is_array($first)) {
            $keys = [];
            foreach ($table as $values) {
                if (is_array($values)) {
                    foreach (array_keys($values) as $key) $keys[(string)$key] = true;
                }
            }
            $columns = array_merge(['Variable'], array_keys($keys));
            $rows = [];
            foreach ($table as $name => $values) {
                $row = [(string)$name];
                foreach (array_keys($keys) as $key) $row[] = $values[$key] ?? null;
                $rows[] = $row;
            }
            $sections[] = ['title' => 'Descriptive statistics', 'columns' => $columns, 'rows' => $rows];
        } else {
            $rows = [];
            foreach ($table as $category => $count) $rows[] = [(string)$category, $count];
            $sections[] = ['title' => 'Frequency distribution', 'columns' => ['Category', 'Count'], 'rows' => $rows];
        }
    }

    $matrix = $result['matrix'] ?? null;
    if (is_array($matrix) && $matrix) {
        $variables = array_keys($matrix);
        $rows = [];
        foreach ($matrix as $variable => $values) {
            $row = [(string)$variable];
            foreach ($variables as $column) $row[] = is_array($values) ? ($values[$column] ?? null) : null;
            $rows[] = $row;
        }
        $sections[] = ['title' => 'Correlation matrix', 'columns' => array_merge(['Variable'], $variables), 'rows' => $rows];
    }

    $contingency = $result['contingency_table'] ?? null;
    if (is_array($contingency) && $contingency) {
        $rowNames = [];
        foreach ($contingency as $values) if (is_array($values)) foreach (array_keys($values) as $name) $rowNames[(string)$name] = true;
        $rowNames = array_keys($rowNames);
        $rows = [];
        foreach ($rowNames as $name) {
            $row = [$name];
            foreach ($contingency as $values) $row[] = is_array($values) ? ($values[$name] ?? 0) : 0;
            $rows[] = $row;
        }
        $sections[] = ['title' => 'Contingency table', 'columns' => array_merge(['Category'], array_map('strval', array_keys($contingency))), 'rows' => $rows];
    }

    $groups = $result['groups'] ?? null;
    if (is_array($groups) && $groups) {
        $keys = [];
        foreach ($groups as $values) if (is_array($values)) foreach (array_keys($values) as $key) $keys[(string)$key] = true;
        $rows = [];
        foreach ($groups as $name => $values) {
            $row = [(string)$name];
            foreach (array_keys($keys) as $key) $row[] = is_array($values) ? ($values[$key] ?? null) : null;
            $rows[] = $row;
        }
        $sections[] = ['title' => 'Group summaries', 'columns' => array_merge(['Group'], array_keys($keys)), 'rows' => $rows];
    }

    if (!empty($result['predictor']) && !empty($result['outcome'])) {
        $sections[] = ['title' => 'Regression coefficients', 'columns' => ['Term', 'Estimate'], 'rows' => [
            ['Intercept', $result['intercept'] ?? null],
            [(string)$result['predictor'] . ' slope', $result['slope'] ?? null],
        ]];
    }

    $groupMeans = $result['group_means'] ?? null;
    if (is_array($groupMeans) && $groupMeans && empty($groups)) {
        $rows = [];
        foreach ($groupMeans as $name => $mean) $rows[] = [(string)$name, $mean];
        $sections[] = ['title' => 'Group means', 'columns' => ['Group', 'Mean'], 'rows' => $rows];
    }

    $excluded = ['title','method','interpretation','discussion','table','matrix','contingency_table','groups','group_means','selected_variables','variables','numeric_columns','actual_sample','predicted_sample','labels','values','forecast','history'];
    $metrics = [];
    foreach ($result as $key => $value) {
        if (in_array((string)$key, $excluded, true)) continue;
        if (is_scalar($value) || $value === null) $metrics[] = [(string)$key, $value];
        elseif (is_array($value) && $value && array_is_list($value)) $metrics[] = [(string)$key, implode(', ', array_map(static function ($item): string { return is_scalar($item) || $item === null ? (string)$item : json_encode($item, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE); }, $value))];
    }
    if ($metrics) $sections[] = ['title' => 'Additional results', 'columns' => ['Measure', 'Value'], 'rows' => $metrics];
    return $sections;
}

function analysis_discussion(string $kind, array $result): string
{
    $interpretation = trim((string)($result['interpretation'] ?? ''));
    if ($kind === 'descriptive') {
        $means = [];
        foreach (($result['table'] ?? []) as $name => $stats) if (is_array($stats) && isset($stats['mean']) && is_numeric($stats['mean'])) $means[(string)$name] = (float)$stats['mean'];
        if ($means) {
            asort($means); $lowest = array_key_first($means); $highest = array_key_last($means);
            $detail = 'Among the summarized numeric variables, the highest mean is ' . $highest . ' (' . number_format($means[$highest], 3) . ') and the lowest is ' . $lowest . ' (' . number_format($means[$lowest], 3) . ').';
        } else $detail = 'No numeric columns had enough valid values for means.';
        return $detail . ' Review means together with standard deviations and quartiles; numeric-coded categories should be interpreted using the dataset codebook.';
    }
    if ($kind === 'frequency') {
        $counts = $result['table'] ?? [];
        if (is_array($counts) && $counts) {
            arsort($counts);
            $category = (string)array_key_first($counts);
            $count = (int)reset($counts);
            $total = (int)($result['total'] ?? array_sum($counts));
            $share = $total > 0 ? round(100 * $count / $total, 1) : 0;
            return 'The most common observed category is ' . $category . ' (' . $count . ' of ' . $total . ', ' . $share . '%). Compare this distribution with the codebook and consider whether missing responses or capped categories affect interpretation.';
        }
    }
    if ($kind === 'correlation') {
        $matrix = $result['matrix'] ?? [];
        $best = null;
        foreach ($matrix as $a => $values) foreach ((array)$values as $b => $value) {
            if ((string)$a === (string)$b || !is_numeric($value)) continue;
            if ($best === null || abs((float)$value) > abs($best['r'])) $best = ['a'=>(string)$a, 'b'=>(string)$b, 'r'=>(float)$value];
        }
        if ($best) return 'The strongest pairwise linear association in the computed matrix is ' . $best['a'] . ' with ' . $best['b'] . ' (r=' . number_format($best['r'], 3) . '). Correlation describes association, not causation; check variable coding, outliers and study design.';
    }
    if ($kind === 'ttest') {
        $groups = $result['groups'] ?? [];
        $means = [];
        foreach ($groups as $name => $stats) if (isset($stats['mean'])) $means[] = (string)$name . ': mean ' . number_format((float)$stats['mean'], 3) . ' (n=' . (int)($stats['n'] ?? 0) . ')';
        $p = isset($result['p_value']) ? number_format((float)$result['p_value'], 4) : 'unavailable';
        return 'Observed group summaries: ' . ($means ? implode('; ', $means) : 'not available') . '. Welch test p=' . $p . '. Consider confidence intervals, sample sizes, assumptions and practical importance; the test does not establish a causal effect.';
    }
    if ($kind === 'chi_square') {
        $p = isset($result['p_value']) ? number_format((float)$result['p_value'], 4) : 'unavailable';
        $note = isset($result['expected_minimum']) && (float)$result['expected_minimum'] < 5 ? ' Some expected cell counts are below 5, so the chi-square approximation may be unreliable; combine categories only when substantively justified or use an exact method.' : ' Review expected cell counts and sampling assumptions before interpreting the test.';
        return 'The chi-square test p-value is ' . $p . '.' . $note . ' This test assesses association and does not establish causality.';
    }
    if ($kind === 'regression') {
        $r2 = isset($result['r_squared']) ? number_format(100 * (float)$result['r_squared'], 2) . '%' : 'unavailable';
        $p = isset($result['p_value_slope']) ? number_format((float)$result['p_value_slope'], 4) : 'unavailable';
        return 'The fitted line explains ' . $r2 . ' of the observed outcome variation (R-squared); the slope test p-value is ' . $p . '. Check residual assumptions, influential points and out-of-sample performance. The fitted relationship is not causal evidence.';
    }
    if ($kind === 'anova') {
        $p = isset($result['p_value']) ? number_format((float)$result['p_value'], 4) : 'unavailable';
        $names = array_keys((array)($result['group_means'] ?? []));
        $means = [];
        foreach (($result['group_means'] ?? []) as $name => $mean) $means[] = (string)$name . ': ' . number_format((float)$mean, 3);
        return 'The one-way ANOVA p-value is ' . $p . ' across ' . (int)($result['group_count'] ?? count($names)) . ' groups' . ($means ? ' (group means: ' . implode('; ', $means) . ')' : '') . '. A significant omnibus result does not identify which groups differ; use an appropriate post-hoc comparison and check model assumptions.';
    }
    return $interpretation !== '' ? $interpretation : 'Review the tabulated results alongside the dataset definitions and study design.';
}

function analysis_cell_text($value): string
{
    if ($value === null) return '—';
    if (is_bool($value)) return $value ? 'Yes' : 'No';
    if (is_array($value)) return json_encode($value, JSON_UNESCAPED_UNICODE | JSON_INVALID_UTF8_SUBSTITUTE) ?: '';
    return (string)$value;
}

function render_analysis_tables(array $result): string
{
    $html = '';
    foreach (analysis_result_tables($result) as $section) {
        $html .= '<h3>' . e((string)$section['title']) . '</h3><div class="table-wrap"><table><thead><tr>';
        foreach ($section['columns'] as $column) $html .= '<th>' . e((string)$column) . '</th>';
        $html .= '</tr></thead><tbody>';
        foreach ($section['rows'] as $row) {
            $html .= '<tr>';
            foreach ($row as $cell) $html .= '<td>' . e(analysis_cell_text($cell)) . '</td>';
            $html .= '</tr>';
        }
        $html .= '</tbody></table></div>';
    }
    return $html;
}
