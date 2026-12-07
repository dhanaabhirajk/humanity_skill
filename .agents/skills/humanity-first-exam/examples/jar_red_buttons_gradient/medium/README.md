# jar_buttons_mixed_medium_143

- **Archetype**: `jar_buttons`
- **Difficulty**: `medium`
- **Ground Truth**: `5`
- **Grading Mode**: `exact_set`

## Prompt

Look carefully at the 5 numbered jars (1 to 5). Each jar contains 10 small buttons.
Which numbered jars contain between 1 and 7 red buttons?
Answer with only the qualifying jar number(s) separated by commas, or 'None' if no jar qualifies.

## Why Easy for Humans / Hard for Agents

Humans filter by the color red pre-attentively and count the red buttons in each jar (ignoring non-red buttons), checking 1 <= red_count <= 7. Every jar has 10 buttons total, so total-count heuristics fail.

## Agent Traps

- **salience_bias**: Jar(s) [3] contain 10 red buttons—visually salient red, but exceeding the <= 7 red button limit. (trap answers: `['3', 'Jar 3']`)
- **near_boundary_counting_error**: Jar(s) [3, 4] have 8-10 red buttons; off-by-one counting errors cause agents to misclassify them as <= 7. (trap answers: `['3,4', '3', '4']`)
- **total_count_trap**: Every jar contains 10 total buttons; agents that count all buttons regardless of color falsely conclude 'None'. (trap answers: `['None', 'none', '0']`)
