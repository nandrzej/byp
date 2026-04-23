---
created: 2026-04-23T17:53:44.175Z
title: Fix identified engine stealth and stability issues
area: engine
files:
  - src/byp/engine/driver.py:410
  - src/byp/engine/driver.py:412
  - src/byp/engine/driver.py:213
  - src/byp/engine/driver.py:341
---

## Problem

During the code walkthrough, several potential issues were identified in the browser engine:
1. **Redundant Duration Calculation**: In `src/byp/engine/driver.py`, `duration = time.time() - start_time` is calculated twice (lines 410 and 412).
2. **Deadlock Potential**: The `_solve_pending_captchas` method in `src/byp/engine/driver.py` manages `asyncio` loops across threads which might be brittle.
3. **Staleness Logic**: `execute_action` relies on `last_snapshot.json` and `nth(index)` locators, which may target the wrong element if the DOM changes between snapshotting and action.

## Solution

1. Remove the redundant line in `driver.py`.
2. Review and harden the `asyncio` loop management in `_solve_pending_captchas` to ensure thread safety and avoid deadlocks.
3. Consider adding a more robust element validation check in `execute_action` beyond just visibility/count, perhaps by checking element attributes or text against the snapshot data.
