#!/usr/bin/env python
"""Test backend imports"""
import sys
import traceback

print("=" * 60)
print("BACKEND IMPORT TEST")
print("=" * 60)

# Test 1: Import FastAPI
print("\n[1] Testing FastAPI import...")
try:
    from fastapi import FastAPI, HTTPException
    print("✓ FastAPI imported successfully")
except Exception as e:
    print(f"✗ FastAPI import failed: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 2: Import multi_hand_api
print("\n[2] Testing multi_hand_api import...")
try:
    from multi_hand_api import router
    print("✓ multi_hand_api imported successfully")
    print(f"  Router prefix: {router.prefix}")
    print(f"  Router routes: {len(router.routes)}")
except Exception as e:
    print(f"✗ multi_hand_api import failed: {e}")
    traceback.print_exc()
    sys.exit(1)

# Test 3: Import main
print("\n[3] Testing main import...")
try:
    import main
    print("✓ main imported successfully")
except Exception as e:
    print(f"✗ main import failed: {e}")
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 60)
print("ALL TESTS PASSED")
print("=" * 60)
