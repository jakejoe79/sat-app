#!/usr/bin/env python3
"""
End-to-End Test Suite for Phase 1 Blackjack Engine
Tests all core flows and edge cases
"""
import requests
import json
import time
from typing import Dict, Any, Optional

BASE_URL = "http://localhost:8000"
PHASE1_URL = f"{BASE_URL}/api/phase1"

# ANSI colors for output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"

def log_pass(msg: str):
    print(f"{GREEN}✓ {msg}{RESET}")

def log_fail(msg: str):
    print(f"{RED}✗ {msg}{RESET}")

def log_info(msg: str):
    print(f"{BLUE}ℹ {msg}{RESET}")

def log_warn(msg: str):
    print(f"{YELLOW}⚠ {msg}{RESET}")

def test_create_session() -> Optional[str]:
    """Test: Create Session (Phase 0)"""
    print(f"\n{BLUE}=== Test 1: Create Session ==={RESET}")
    try:
        resp = requests.post(
            f"{BASE_URL}/api/sessions",
            json={
                "type": "manual",
                "storage": "memory",
                "rolling_limit": 5000
            }
        )
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}: {resp.text}")
            return None
        
        data = resp.json()
        session_id = data.get("session_id")
        
        if not session_id:
            log_fail("No session_id in response")
            return None
        
        if data.get("hands") != 0:
            log_fail(f"Expected hands=0, got {data.get('hands')}")
            return None
        
        log_pass(f"Session created: {session_id}")
        log_info(f"Response: {json.dumps(data, indent=2)}")
        return session_id
    except Exception as e:
        log_fail(f"Exception: {e}")
        return None

def test_list_sessions(expected_count: int = 1) -> bool:
    """Test: List Sessions"""
    print(f"\n{BLUE}=== Test 2: List Sessions ==={RESET}")
    try:
        resp = requests.get(f"{BASE_URL}/api/sessions")
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}")
            return False
        
        data = resp.json()
        if not isinstance(data, list):
            log_fail(f"Expected list, got {type(data)}")
            return False
        
        if len(data) < expected_count:
            log_fail(f"Expected at least {expected_count} sessions, got {len(data)}")
            return False
        
        log_pass(f"Listed {len(data)} sessions")
        log_info(f"First session: {json.dumps(data[0], indent=2)}")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def test_manual_ingest(session_id: str, num_hands: int = 3) -> bool:
    """Test: Manual Ingest"""
    print(f"\n{BLUE}=== Test 3: Manual Ingest ({num_hands} hands) ==={RESET}")
    try:
        outcomes = ["WIN", "LOSS", "PUSH"]
        actions = ["HIT", "STAND"]
        
        for i in range(num_hands):
            event = {
                "ts": int(time.time()),
                "rulesId": "8D_H17_DAS_LS_3to2",
                "playerKey": f"HARD_{12 + i}",
                "dealerUpcard": str((i % 6) + 2),
                "userAction": actions[i % 2],
                "recommendedAction": actions[i % 2],
                "outcome": outcomes[i % 3],
                "source": "manual",
                "netUnits": float(1 if outcomes[i % 3] == "WIN" else -1),
                "betUnits": 1.0
            }
            
            resp = requests.post(
                f"{BASE_URL}/api/sessions/{session_id}/events",
                json=event
            )
            
            if resp.status_code != 200:
                log_fail(f"Hand {i+1}: Expected 200, got {resp.status_code}: {resp.text}")
                return False
            
            data = resp.json()
            if not data.get("success"):
                log_fail(f"Hand {i+1}: success=false")
                return False
            
            log_info(f"Hand {i+1} ingested: {event['outcome']}")
        
        log_pass(f"Ingested {num_hands} hands")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def test_snapshot(session_id: str) -> Optional[Dict[str, Any]]:
    """Test: Get Snapshot"""
    print(f"\n{BLUE}=== Test 4: Get Snapshot ==={RESET}")
    try:
        resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}/snapshot")
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}")
            return None
        
        data = resp.json()
        
        # Validate structure
        required_keys = ["kpis", "distributions", "tables", "series"]
        for key in required_keys:
            if key not in data:
                log_fail(f"Missing key: {key}")
                return None
        
        kpis = data.get("kpis", {})
        hands = kpis.get("hands", 0)
        net_total = kpis.get("netUnitsTotal", 0)
        
        log_pass(f"Snapshot retrieved: {hands} hands, net={net_total}")
        log_info(f"KPIs: {json.dumps(kpis, indent=2)}")
        
        return data
    except Exception as e:
        log_fail(f"Exception: {e}")
        return None

def test_rules_list() -> bool:
    """Test: List Rules (Phase 1)"""
    print(f"\n{BLUE}=== Test 5: List Rules ==={RESET}")
    try:
        resp = requests.get(f"{PHASE1_URL}/rules")
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}")
            return False
        
        data = resp.json()
        rules = data.get("rules", [])
        
        if len(rules) < 4:
            log_fail(f"Expected at least 4 presets, got {len(rules)}")
            return False
        
        log_pass(f"Listed {len(rules)} rule presets")
        
        # Check first preset structure
        first = rules[0]
        required_fields = ["rules_id", "num_decks", "dealer_hits_soft_17"]
        for field in required_fields:
            if field not in first:
                log_fail(f"Missing field in preset: {field}")
                return False
        
        log_info(f"First preset: {first['rules_id']}")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def test_simulate(session_id: str, num_hands: int = 100) -> bool:
    """Test: Simulate (Phase 1)"""
    print(f"\n{BLUE}=== Test 6: Simulate ({num_hands} hands) ==={RESET}")
    try:
        start = time.time()
        resp = requests.post(
            f"{PHASE1_URL}/sessions/{session_id}/simulate",
            json={
                "rules_id": "8D_H17_DAS_LS_3to2",
                "num_hands": num_hands,
                "casino_label": "test_casino"
            }
        )
        elapsed = time.time() - start
        
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}: {resp.text}")
            return False
        
        data = resp.json()
        if not data.get("success"):
            log_fail(f"success=false: {data.get('error')}")
            return False
        
        hands_sim = data.get("hands_simulated", 0)
        if hands_sim != num_hands:
            log_fail(f"Expected {num_hands} hands, got {hands_sim}")
            return False
        
        log_pass(f"Simulated {hands_sim} hands in {elapsed:.2f}s")
        
        # Check snapshot
        snapshot = data.get("snapshot", {})
        kpis = snapshot.get("kpis", {})
        log_info(f"Updated KPIs: hands={kpis.get('hands')}, net={kpis.get('netUnitsTotal')}")
        
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def test_empty_snapshot() -> bool:
    """Test: Empty Session Snapshot (Edge Case)"""
    print(f"\n{BLUE}=== Test 7: Empty Session Snapshot ==={RESET}")
    try:
        # Create empty session
        resp = requests.post(
            f"{BASE_URL}/api/sessions",
            json={"type": "manual", "storage": "memory", "rolling_limit": 5000}
        )
        session_id = resp.json().get("session_id")
        
        # Get snapshot without ingesting
        resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}/snapshot")
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}")
            return False
        
        data = resp.json()
        kpis = data.get("kpis", {})
        
        if kpis.get("hands") != 0:
            log_fail(f"Expected hands=0, got {kpis.get('hands')}")
            return False
        
        log_pass("Empty snapshot handled correctly")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def test_large_simulate() -> bool:
    """Test: Large Simulate (10k hands) - Load Test"""
    print(f"\n{BLUE}=== Test 8: Large Simulate (10k hands) ==={RESET}")
    try:
        # Create session
        resp = requests.post(
            f"{BASE_URL}/api/sessions",
            json={"type": "manual", "storage": "memory", "rolling_limit": 50000}
        )
        session_id = resp.json().get("session_id")
        
        # Simulate 10k hands
        start = time.time()
        resp = requests.post(
            f"{PHASE1_URL}/sessions/{session_id}/simulate",
            json={
                "rules_id": "8D_H17_DAS_LS_3to2",
                "num_hands": 10000,
                "casino_label": "load_test"
            }
        )
        elapsed = time.time() - start
        
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}")
            return False
        
        data = resp.json()
        hands_sim = data.get("hands_simulated", 0)
        
        if elapsed > 30:
            log_warn(f"Simulation took {elapsed:.2f}s (target: < 30s)")
        else:
            log_pass(f"Simulated {hands_sim} hands in {elapsed:.2f}s")
        
        # Fetch snapshot multiple times
        for i in range(3):
            start = time.time()
            resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}/snapshot")
            fetch_time = time.time() - start
            
            if resp.status_code != 200:
                log_fail(f"Snapshot fetch {i+1}: Expected 200, got {resp.status_code}")
                return False
            
            log_info(f"Snapshot fetch {i+1}: {fetch_time*1000:.1f}ms")
        
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def test_reset_session(session_id: str) -> bool:
    """Test: Reset Session"""
    print(f"\n{BLUE}=== Test 9: Reset Session ==={RESET}")
    try:
        resp = requests.post(f"{BASE_URL}/api/sessions/{session_id}/reset")
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}")
            return False
        
        # Verify snapshot is reset
        resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}/snapshot")
        data = resp.json()
        kpis = data.get("kpis", {})
        
        if kpis.get("hands") != 0:
            log_fail(f"Expected hands=0 after reset, got {kpis.get('hands')}")
            return False
        
        log_pass("Session reset successfully")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def test_delete_session(session_id: str) -> bool:
    """Test: Delete Session"""
    print(f"\n{BLUE}=== Test 10: Delete Session ==={RESET}")
    try:
        resp = requests.delete(f"{BASE_URL}/api/sessions/{session_id}")
        if resp.status_code != 200:
            log_fail(f"Expected 200, got {resp.status_code}")
            return False
        
        # Verify session is gone
        resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}")
        if resp.status_code == 200:
            log_fail("Session still exists after delete")
            return False
        
        log_pass("Session deleted successfully")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False

def main():
    print(f"\n{BLUE}{'='*60}")
    print(f"Phase 1 Blackjack Engine - E2E Test Suite")
    print(f"{'='*60}{RESET}\n")
    
    # Check backend is running
    try:
        resp = requests.get(f"{BASE_URL}/health", timeout=2)
        if resp.status_code != 200:
            log_fail("Backend health check failed")
            return
        log_pass("Backend is running")
    except Exception as e:
        log_fail(f"Cannot connect to backend at {BASE_URL}: {e}")
        return
    
    # Run core flow tests
    session_id = test_create_session()
    if not session_id:
        log_fail("Cannot proceed without session")
        return
    
    test_list_sessions()
    test_manual_ingest(session_id, num_hands=3)
    snapshot = test_snapshot(session_id)
    test_rules_list()
    test_simulate(session_id, num_hands=100)
    
    # Run edge case tests
    test_empty_snapshot()
    test_large_simulate()
    
    # Run cleanup tests
    test_reset_session(session_id)
    test_delete_session(session_id)
    
    # Run Phase 2 tests
    test_split_round_ingest()
    test_split_round_multiple_spots()
    
    print(f"\n{BLUE}{'='*60}")
    print(f"E2E Test Suite Complete")
    print(f"{'='*60}{RESET}\n")

if __name__ == "__main__":
    main()


def test_split_round_ingest() -> bool:
    """Test: Split Round Ingestion + Snapshot (Phase 2 - Task 1.10)"""
    print(f"\n{BLUE}=== Test 11: Split Round Ingest + Snapshot ==={RESET}")
    try:
        # 1. Create session
        resp = requests.post(
            f"{BASE_URL}/api/sessions",
            json={
                "type": "manual",
                "storage": "memory",
                "rolling_limit": 5000
            }
        )
        if resp.status_code != 200:
            log_fail(f"Create session: Expected 200, got {resp.status_code}")
            return False
        
        session_id = resp.json().get("session_id")
        log_info(f"Created session: {session_id}")
        
        # 2. Get initial snapshot (baseline)
        resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}/snapshot")
        if resp.status_code != 200:
            log_fail(f"Initial snapshot: Expected 200, got {resp.status_code}")
            return False
        
        initial_snap = resp.json()
        initial_rounds = initial_snap.get("kpis", {}).get("rounds", 0)
        initial_split_count = 0
        
        # Find SPLIT in initial actions
        for freq in initial_snap.get("distributions", {}).get("actions", {}).get("frequencies", []):
            if freq.get("key") == "SPLIT":
                initial_split_count = freq.get("count", 0)
                break
        
        log_info(f"Initial: rounds={initial_rounds}, SPLIT count={initial_split_count}")
        
        # 3. POST split_round with 3 hands
        split_payload = {
            "rulesId": "6D_H17_DAS_LS_3to2",
            "dealerUpcard": "6",
            "originPlayerKey": "PAIR_8",
            "source": "manual",
            "casinoLabel": "test_casino",
            "hands": [
                {
                    "playerKey": "HARD_16",
                    "userAction": "STAND",
                    "outcome": "LOSS",
                    "netUnits": -1.0,
                    "betUnits": 1.0
                },
                {
                    "playerKey": "HARD_11",
                    "userAction": "DOUBLE",
                    "outcome": "WIN",
                    "netUnits": 2.0,
                    "betUnits": 2.0
                },
                {
                    "playerKey": "HARD_18",
                    "userAction": "STAND",
                    "outcome": "PUSH",
                    "netUnits": 0.0,
                    "betUnits": 1.0
                }
            ]
        }
        
        resp = requests.post(
            f"{PHASE1_URL}/sessions/{session_id}/events/split_round",
            json=split_payload
        )
        
        if resp.status_code != 200:
            log_fail(f"Split round POST: Expected 200, got {resp.status_code}: {resp.text}")
            return False
        
        split_resp = resp.json()
        if not split_resp.get("success"):
            log_fail(f"Split round: success=false")
            return False
        
        round_id = split_resp.get("roundId")
        hands_ingested = split_resp.get("handsIngested")
        
        if hands_ingested != 3:
            log_fail(f"Expected 3 hands ingested, got {hands_ingested}")
            return False
        
        log_pass(f"Split round ingested: roundId={round_id}, hands={hands_ingested}")
        
        # 4. Fetch updated snapshot
        resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}/snapshot")
        if resp.status_code != 200:
            log_fail(f"Updated snapshot: Expected 200, got {resp.status_code}")
            return False
        
        updated_snap = resp.json()
        
        # 5. Verify kpis.rounds incremented by 1
        updated_rounds = updated_snap.get("kpis", {}).get("rounds", 0)
        if updated_rounds != initial_rounds + 1:
            log_fail(f"Expected rounds={initial_rounds + 1}, got {updated_rounds}")
            return False
        
        log_pass(f"kpis.rounds incremented: {initial_rounds} → {updated_rounds}")
        
        # 6. Verify SPLIT action incremented by 1
        updated_split_count = 0
        for freq in updated_snap.get("distributions", {}).get("actions", {}).get("frequencies", []):
            if freq.get("key") == "SPLIT":
                updated_split_count = freq.get("count", 0)
                break
        
        if updated_split_count != initial_split_count + 1:
            log_fail(f"Expected SPLIT count={initial_split_count + 1}, got {updated_split_count}")
            return False
        
        log_pass(f"SPLIT action incremented: {initial_split_count} → {updated_split_count}")
        
        # 7. Verify splitSpots table contains the (rulesId, originPlayerKey, dealerUpcard) row
        split_spots = updated_snap.get("tables", {}).get("splitSpots", [])
        
        found_spot = False
        for spot in split_spots:
            if (spot.get("rulesId") == "6D_H17_DAS_LS_3to2" and
                spot.get("originPlayerKey") == "PAIR_8" and
                spot.get("dealerUpcard") == "6"):
                found_spot = True
                
                # Verify spot stats
                if spot.get("hands") != 1:
                    log_fail(f"Expected splitSpot hands=1, got {spot.get('hands')}")
                    return False
                
                # Net from index 0 only: -1.0
                if spot.get("netUnitsTotal") != -1.0:
                    log_fail(f"Expected netUnitsTotal=-1.0, got {spot.get('netUnitsTotal')}")
                    return False
                
                log_pass(f"splitSpots row found: {spot}")
                break
        
        if not found_spot:
            log_fail(f"splitSpots row not found for (6D_H17_DAS_LS_3to2, PAIR_8, 6)")
            log_info(f"Available splitSpots: {split_spots}")
            return False
        
        # 8. Verify hands count incremented by 3
        updated_hands = updated_snap.get("kpis", {}).get("hands", 0)
        initial_hands = initial_snap.get("kpis", {}).get("hands", 0)
        if updated_hands != initial_hands + 3:
            log_fail(f"Expected hands={initial_hands + 3}, got {updated_hands}")
            return False
        
        log_pass(f"kpis.hands incremented: {initial_hands} → {updated_hands}")
        
        log_pass("Split round E2E test passed")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_split_round_multiple_spots() -> bool:
    """Test: Multiple split rounds at different spots (Phase 2 - Task 1.10 extended)"""
    print(f"\n{BLUE}=== Test 12: Multiple Split Spots ==={RESET}")
    try:
        # Create session
        resp = requests.post(
            f"{BASE_URL}/api/sessions",
            json={
                "type": "manual",
                "storage": "memory",
                "rolling_limit": 5000
            }
        )
        session_id = resp.json().get("session_id")
        
        # Ingest split round 1: PAIR_8 vs 6
        resp = requests.post(
            f"{PHASE1_URL}/sessions/{session_id}/events/split_round",
            json={
                "rulesId": "6D_H17_DAS_LS_3to2",
                "dealerUpcard": "6",
                "originPlayerKey": "PAIR_8",
                "hands": [
                    {"playerKey": "HARD_16", "userAction": "STAND", "outcome": "WIN", "netUnits": 1.0, "betUnits": 1.0},
                    {"playerKey": "HARD_11", "userAction": "STAND", "outcome": "LOSS", "netUnits": -1.0, "betUnits": 1.0},
                ]
            }
        )
        if resp.status_code != 200:
            log_fail(f"Split round 1: {resp.status_code}")
            return False
        
        # Ingest split round 2: PAIR_9 vs 7
        resp = requests.post(
            f"{PHASE1_URL}/sessions/{session_id}/events/split_round",
            json={
                "rulesId": "6D_H17_DAS_LS_3to2",
                "dealerUpcard": "7",
                "originPlayerKey": "PAIR_9",
                "hands": [
                    {"playerKey": "HARD_18", "userAction": "STAND", "outcome": "WIN", "netUnits": 1.0, "betUnits": 1.0},
                    {"playerKey": "HARD_18", "userAction": "STAND", "outcome": "WIN", "netUnits": 1.0, "betUnits": 1.0},
                ]
            }
        )
        if resp.status_code != 200:
            log_fail(f"Split round 2: {resp.status_code}")
            return False
        
        # Fetch snapshot
        resp = requests.get(f"{BASE_URL}/api/sessions/{session_id}/snapshot")
        snap = resp.json()
        
        # Verify splitSpots has 2 rows
        split_spots = snap.get("tables", {}).get("splitSpots", [])
        if len(split_spots) != 2:
            log_fail(f"Expected 2 splitSpots rows, got {len(split_spots)}")
            return False
        
        # Verify each spot
        spot_keys = {(s["originPlayerKey"], s["dealerUpcard"]) for s in split_spots}
        expected_keys = {("PAIR_8", "6"), ("PAIR_9", "7")}
        if spot_keys != expected_keys:
            log_fail(f"Expected spots {expected_keys}, got {spot_keys}")
            return False
        
        log_pass(f"Multiple split spots tracked correctly: {split_spots}")
        return True
    except Exception as e:
        log_fail(f"Exception: {e}")
        return False
