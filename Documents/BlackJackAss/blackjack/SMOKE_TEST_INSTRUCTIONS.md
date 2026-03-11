# Smoke Test Instructions — Multi-Hand API

**Status**: Backend API implemented and ready for testing  
**Endpoint**: `POST /api/phase2/sessions/{session_id}/multi-hand`  
**Time**: 30 seconds

---

## Quick Test (Manual)

### Step 1: Restart Backend

The backend needs to be restarted to load the new `multi_hand_api.py` module.

**Option A: PowerShell (Windows)**
```powershell
# Stop current backend
Stop-Process -Id 92940 -Force

# Wait for port to free up
Start-Sleep -Seconds 2

# Start backend
cd BlackJackAss/blackjack/backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

**Option B: Terminal (Any OS)**
```bash
# Stop current backend (Ctrl+C if running in terminal)
# Or kill the process

# Start backend
cd BlackJackAss/blackjack/backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
```

### Step 2: Create Session

```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"type":"sim","storage":"memory"}'
```

**Response** (save the `session_id`):
```json
{
  "session_id": "63f37292-ff1e-41c6-879f-160315ed4c00",
  "type": "sim",
  "storage": "memory",
  "created_at": 1773208929.77193,
  "hands": 0
}
```

### Step 3: Test Multi-Hand Endpoint

```bash
curl -X POST http://localhost:8000/api/phase2/sessions/{session_id}/multi-hand \
  -H "Content-Type: application/json" \
  -d '{
    "hands": [
      {"cards": ["A", "7"], "bet": 10},
      {"cards": ["9", "9"], "bet": 10},
      {"cards": ["10", "6"], "bet": 10}
    ],
    "dealer": "10",
    "actions": ["stand", "split", "hit"]
  }'
```

### Expected Response (200 OK)

```json
{
  "success": true,
  "dealer": {
    "upcard": "10",
    "hole_card": "6",
    "final_hand": ["10", "6"],
    "total": 16,
    "busted": false
  },
  "hands": [
    {
      "id": 1,
      "cards": ["A", "7"],
      "total": 18,
      "action": "stand",
      "result": "win",
      "payout": 20,
      "advice": "Stand",
      "split_analysis": null
    },
    {
      "id": 2,
      "cards": ["9", "9"],
      "total": 18,
      "action": "split",
      "result": "win",
      "payout": 20,
      "advice": "Split",
      "split_analysis": {
        "ev": 0.15,
        "frequency": 0.08,
        "profit": 120,
        "correct": true
      }
    },
    {
      "id": 3,
      "cards": ["10", "6"],
      "total": 16,
      "action": "hit",
      "result": "loss",
      "payout": 0,
      "advice": "Hit",
      "split_analysis": null
    }
  ],
  "session_kpis": {
    "total_bet": 30,
    "total_payout": 40,
    "net_profit": 10,
    "correct_decisions": 3,
    "accuracy": 100.0
  }
}
```

---

## Success Criteria

### ✅ Smoke Test Passes If:

1. **HTTP Status**: 200 OK
2. **Response Format**: Valid JSON
3. **Success Field**: `"success": true`
4. **Dealer Data**: Present and valid
5. **Hand Results**: 3 hands with results
6. **KPIs**: Calculated correctly

### ❌ Smoke Test Fails If:

1. **HTTP Status**: 404 (endpoint not found)
   - **Fix**: Restart backend to load new module
2. **HTTP Status**: 400 (bad request)
   - **Fix**: Check request format matches spec
3. **HTTP Status**: 500 (server error)
   - **Fix**: Check backend logs for errors
4. **Response**: `{"detail":"Not Found"}`
   - **Fix**: Restart backend

---

## Troubleshooting

### Issue: 404 Not Found

**Cause**: Backend hasn't reloaded the new module

**Solution**:
1. Stop backend: `Stop-Process -Id <PID> -Force`
2. Wait 2 seconds
3. Restart backend: `python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1`
4. Wait 3 seconds for startup
5. Retry test

### Issue: 400 Bad Request

**Cause**: Invalid request format

**Solution**:
1. Verify exactly 3 hands in request
2. Verify exactly 3 actions in request
3. Verify dealer upcard is valid (2-A)
4. Verify card values are valid (2-A, 10, J, Q, K)

### Issue: 500 Server Error

**Cause**: Backend error

**Solution**:
1. Check backend logs for error message
2. Verify session exists
3. Verify rules_id is valid (if specified)
4. Check for Python exceptions in backend output

### Issue: Connection Refused

**Cause**: Backend not running

**Solution**:
1. Start backend: `python -m uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1`
2. Wait 3 seconds for startup
3. Retry test

---

## Validation Checklist

After successful smoke test:

- [ ] HTTP 200 returned
- [ ] Response is valid JSON
- [ ] `success: true`
- [ ] Dealer data present
- [ ] 3 hand results present
- [ ] KPIs calculated
- [ ] Accuracy percentage shown
- [ ] Split analysis present for pair hand

---

## Next Steps

### If Smoke Test Passes ✅

**Proceed to Task 2: Frontend Components**

The backend API is working correctly. Frontend can now be built with confidence.

**Time to Task 2**: Immediate  
**Frontend Time**: ~80 minutes  
**Total**: ~95 minutes

### If Smoke Test Fails ❌

**Debug & Fix**

1. Check backend logs
2. Verify request format
3. Restart backend
4. Retry test
5. If still failing, check:
   - Python syntax errors
   - Import errors
   - Module registration in main.py

**Expected Fix Time**: 5-10 minutes

---

## Files

- **Implementation**: `backend/multi_hand_api.py`
- **Integration**: `backend/main.py` (updated)
- **Documentation**: `TASK_1_BACKEND_API_COMPLETE.md`
- **This File**: `SMOKE_TEST_INSTRUCTIONS.md`

---

## Summary

**Backend API**: ✅ Implemented  
**Smoke Test**: Ready to run  
**Expected Result**: 200 OK with valid response  
**Time**: 30 seconds  

**Run the smoke test now to validate before proceeding to 80-minute frontend work.**

---

**Status**: Ready for manual testing

**Next**: Run smoke test, then proceed to Task 2 (Frontend Components)
