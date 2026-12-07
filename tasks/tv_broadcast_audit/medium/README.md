![Task Image](image.png)

**Prompt**: Inspect the 5 numbered TVs (TV 1 through TV 5) and their bottom coaxial cables.
Which TV(s) satisfy ALL THREE conditions?
1. Its bottom coax cable traces to a wall port labeled LIVE (not DEAD).
2. Its rotary channel dial arrow points directly to an even number (2, 4, 6, or 8). (Read the printed numbers around each dial carefully; dials may be rotated or reversed.)
3. Its TV screen displays between 3 and 5 red circles (inclusive; ignore other colors and non-circular shapes).

Answer with the qualifying TV number(s) (for example: 2 or 2, 4), or None if no TV qualifies.

**Category**: Multi-step visual verification (cable tracing, rotated dials, shape counting), with an image

**Correct answer**: 3 — TV 1 traces to Port 3 (LIVE) and dial points to 2, but has only 2 red circles (plus 3 red squares). TV 2 traces to Port 1 (LIVE) and has 4 red circles, but its dial points to 3 (odd, placed at top 12-o'clock position). TV 3 traces to Port 4 (LIVE), dial points to 6, and screen has 4 red circles (ignoring 2 red triangles) -> PASS. TV 4 traces to Port 5 (LIVE) and dial points to 8, but screen has 7 red circles (>5). TV 5 dial points to 4 and has 5 red circles, but its cable crosses to Port 2 (DEAD).
