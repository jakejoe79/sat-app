# Rules Normalization & Frontend Polish - Complete

## Summary

Implemented full API normalization pattern for rules presets, following the recommended Option A approach. All components now use consistent camelCase throughout the UI while the API layer handles snake_case/camelCase conversion.

## Changes Made

### 1. Created Dedicated RulesPreset Entity
**File**: `frontend/src/entities/RulesPreset.ts`

- `RulesPresetOut`: Backend response shape (snake_case)
- `RulesPreset`: UI type (camelCase with `rulesId`)
- Exported from `entities/index.ts`

### 2. Updated API Layer
**File**: `frontend/src/api/phase1.ts`

- Imports `RulesPresetOut` and `RulesPreset` from entities
- `listRules()` normalizes backend response:
  - Maps `rules_id` → `rulesId`
  - Returns `RulesPreset[]` for UI consumption
- `simulate()` keeps request as snake_case (matches FastAPI model)

### 3. Typed useRules Hook
**File**: `frontend/src/queries/useRules.ts`

- Added explicit `RulesPreset[]` return type
- Components now get proper type inference

### 4. Enhanced DataInput Component
**File**: `frontend/src/components/stats/DataInput.tsx`

- Uses normalized `r.rulesId` from hook
- Added `toNum()` helper to prevent NaN on empty inputs
- Changed `ts` to epoch seconds: `Math.floor(Date.now() / 1000)`
- Fixed form reset with functional update: `setForm(prev => ...)`

### 5. Updated DataPoint Entity
**File**: `frontend/src/entities/DataPoint.ts`

- Changed `ts: string` → `ts: number` (Unix timestamp)
- Matches backend `HandResolvedEvent` model

### 6. Enhanced Query Invalidation
**Files**: `frontend/src/queries/useIngestHand.ts`, `useSimulate.ts`

- Both now invalidate `qk.sessions` on success
- Ensures hands count in DatasetSelector updates after ingest/simulate
- Snapshot updates remain in place

## Architecture

```
Backend (snake_case)
    ↓
API Layer (normalizes)
    ↓
Entities (camelCase)
    ↓
Hooks (typed)
    ↓
Components (consistent camelCase)
```

## Type Safety

- `RulesPreset` type ensures components can't accidentally use `rules_id`
- `DataPoint` type ensures `ts` is always numeric
- `useRules()` returns `RulesPreset[]` with full type inference
- All form inputs validated with `toNum()` helper

## Edge Cases Handled

1. **Empty number inputs**: `toNum()` prevents NaN, defaults to fallback
2. **Timestamp format**: Epoch seconds matches backend snapshot style
3. **Form reset**: Functional update prevents stale closure bugs
4. **Session list updates**: Both ingest and simulate invalidate sessions query

## Files Modified

- ✅ `frontend/src/entities/RulesPreset.ts` (created)
- ✅ `frontend/src/entities/index.ts` (updated)
- ✅ `frontend/src/api/phase1.ts` (updated)
- ✅ `frontend/src/queries/useRules.ts` (updated)
- ✅ `frontend/src/queries/useIngestHand.ts` (updated)
- ✅ `frontend/src/queries/useSimulate.ts` (updated)
- ✅ `frontend/src/components/stats/DataInput.tsx` (updated)
- ✅ `frontend/src/entities/DataPoint.ts` (updated)

## Status

✅ **COMPLETE**: Full stack is production-ready with proper type safety and normalization pattern.

All components now use consistent camelCase throughout the UI, with a single normalization point in the API layer. Edge cases are handled robustly, and query invalidation ensures the UI stays in sync.
