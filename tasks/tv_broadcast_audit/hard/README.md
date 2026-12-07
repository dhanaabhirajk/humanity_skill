# TV Broadcast Audit (hard)

**Ground truth:** `None`

No TV satisfies all three rules: TV 1 traces to Port 4 (LIVE) and dial=4, but has 6 red circles (>5, FAIL). TV 2 traces to Port 1 (LIVE) and has 4 red circles, but its CCW dial points to 5 at the 6-o'clock position (odd, FAIL). TV 3 traces to Port 5 (LIVE) and dial=2, but has only 2 red circles (plus 3 red triangles and 1 red diamond, FAIL). TV 4 has dial=6 and 4 red circles, but its cable crosses to Port 3 (DEAD, FAIL). TV 5 traces to Port 2 (LIVE) and dial=8, but has 8 red circles (>5, FAIL). Therefore, None qualify.
