#!/usr/bin/env python
"""Test if multi_hand_api can be imported"""

try:
    print("Importing multi_hand_api...")
    from multi_hand_api import router
    print("✓ Successfully imported router")
    print(f"  Router prefix: {router.prefix}")
    print(f"  Router routes: {len(router.routes)}")
    for route in router.routes:
        print(f"    - {route.path} ({route.methods})")
except Exception as e:
    print(f"✗ Failed to import: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
