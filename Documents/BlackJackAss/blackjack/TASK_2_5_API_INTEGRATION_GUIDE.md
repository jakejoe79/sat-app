# Task 2.5 — API Integration & Testing

**Status**: ⏳ READY TO START  
**Time**: 5 minutes  
**Date**: March 11, 2026

---

## Objective

Verify backend API is working and test MultiHandTable component with real backend.

---

## Step 1: Verify Backend Health (1 min)

```bash
curl http://localhost:8000/health
```

**Expected**: 200 OK with `{"status":"ok"}`

---

## Step 2: Create Test Session (1 min)

```bash
curl -X POST http://localhost:8000/api/sessions \
  -H "Content-Type: application/json" \
  -d '{"type":"sim","storage":"memory"}'
```

**Save the `session_id` from response**

---

## Step 3: Test Multi-Hand Endpoint (2 min)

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

**Expected**: 200 OK with dealer result, hand results, and KPIs

---

## Step 4: Verify Component Integration (1 min)

The MultiHandTable component already has API integration:
- ✅ Creates session on mount
- ✅ Calls multi-hand endpoint on action
- ✅ Handles responses and updates state
- ✅ Displays results with payouts
- ✅ Shows session KPIs

---

## Success Criteria

✅ Backend responds to health check  
✅ Session creation works  
✅ Multi-hand endpoint returns 200 OK  
✅ Response includes all required fields  
✅ Component renders without errors  

---

## Next Steps

After verification:
1. Frontend is ready for deployment
2. Run full test suite (if needed)
3. Deploy to staging/production

---

**Status**: Ready for manual testing

