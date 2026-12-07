![Task Image](image.png)

**Prompt**: Inspect the 5 numbered TVs (TV 1 through TV 5) and their bottom coaxial cables.
Which TV(s) satisfy ALL THREE conditions?
1. Its bottom coax cable traces to a wall port labeled LIVE (not DEAD).
2. Its rotary channel dial arrow points directly to an even number (2, 4, 6, or 8). (Read the printed numbers around each dial carefully; dials may be rotated or reversed.)
3. Its TV screen displays between 3 and 5 red circles (inclusive; ignore other colors and non-circular shapes).

Answer with the qualifying TV number(s) (for example: 2 or 2, 4), or None if no TV qualifies.

**Category**: Multi-step visual verification (cable tracing, rotated dials, shape counting), with an image

**Correct answer**: 2, 4 — TV 1 traces to DEAD. TV 2 traces to Port 2 (LIVE), dial points to 2, screen has 3 red circles (PASS). TV 3 traces to Port 4 (LIVE), dial points to 6, but screen has 8 red circles (>5, FAIL). TV 4 traces to Port 3 (LIVE), dial points to 8, screen has 5 red circles (PASS). TV 5 traces to Port 5 (LIVE), screen has 4 red circles, but dial points to 5 (odd, FAIL).
