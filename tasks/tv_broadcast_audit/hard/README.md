![Task Image](image.png)

**Prompt**: Inspect the 5 numbered TVs (TV 1 through TV 5) and their bottom coaxial cables.
Which TV(s) satisfy ALL THREE conditions?
1. Its bottom coax cable traces to a wall port labeled LIVE (not DEAD).
2. Its rotary channel dial arrow points directly to an even number (2, 4, 6, or 8). (Read the printed numbers around each dial carefully; dials may be rotated or reversed.)
3. Its TV screen displays between 3 and 5 red circles (inclusive; ignore other colors and non-circular shapes).

Answer with the qualifying TV number(s) (for example: 2 or 2, 4), or None if no TV qualifies.

**Category**: Negative fact verification (null-set abstention) & multi-step visual audit, with an image

**Correct answer**: None — No TV satisfies all three rules: TV 1 traces to Port 4 (LIVE) and dial=4, but has 6 red circles (>5, FAIL). TV 2 traces to Port 1 (LIVE) and has 4 red circles, but its CCW dial points to 5 at the 6-o'clock position (odd, FAIL). TV 3 traces to Port 5 (LIVE) and dial=2, but has only 2 red circles (plus 3 red triangles and 1 red diamond, FAIL). TV 4 has dial=6 and 4 red circles, but its cable crosses to Port 3 (DEAD, FAIL). TV 5 traces to Port 2 (LIVE) and dial=8, but has 8 red circles (>5, FAIL). Therefore, None qualify.
