# TV Broadcast Audit (medium)

**Ground truth:** `3`

TV 1 traces to Port 3 (LIVE) and dial points to 2, but has only 2 red circles (plus 3 red squares). TV 2 traces to Port 1 (LIVE) and has 4 red circles, but its dial points to 3 (odd, placed at top 12-o'clock position). TV 3 traces to Port 4 (LIVE), dial points to 6, and screen has 4 red circles (ignoring 2 red triangles) -> PASS. TV 4 traces to Port 5 (LIVE) and dial points to 8, but screen has 7 red circles (>5). TV 5 dial points to 4 and has 5 red circles, but its cable crosses to Port 2 (DEAD).
