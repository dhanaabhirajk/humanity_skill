![Task Image](image.png)

**Prompt**: Look at this top-down view of 6 numbered round tables (1 to 6), each surrounded by 6 chairs. Every chair has a dark brown curved backrest on its back and an open blue seat facing forward. At which numbered table(s) do ALL 6 chairs face straight inward toward the table (none turned outward or sideways)? Answer with only the table number(s) separated by commas, or 'None'.

**Category**: Visual perception / radial object orientation around tables, with an image

**Correct answer**: 2, 5

**Explain your reasoning, or the twist the model is likely to miss**: Check each table's 6 chairs to verify that every chair has its open blue seat facing the table center and its dark brown curved backrest on the outside. Only Tables 2 and 5 have all 6 chairs facing inward. Each of the other four tables has at least one mis-oriented chair: Table 1 has 1 outward chair (bottom-left), Table 3 has 1 sideways chair (right), Table 4 has 1 outward chair (bottom) and 1 sideways chair (top), and Table 6 has 1 outward chair (top-left). Vision-language models struggle to verify fine-grained local orientation across 36 off-axis rotated icons and often overlook a single flipped or tangential chair.
