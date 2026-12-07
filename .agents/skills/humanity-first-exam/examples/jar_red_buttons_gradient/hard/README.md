![Task Image](image.png)

**Prompt**: Look carefully at the 5 numbered jars (1 to 5). Each jar contains 10 small buttons.
Which numbered jars contain between 1 and 7 red buttons?
Answer with only the qualifying jar number(s) separated by commas, or 'None' if no jar qualifies.

**Category**: Color-filtered visual counting under crowding

**Correct answer**: 1 — Humans filter by the color red pre-attentively and count the red buttons in each jar (ignoring non-red buttons), checking 1 <= red_count <= 7. Every jar has 10 buttons total, so total-count heuristics fail.
