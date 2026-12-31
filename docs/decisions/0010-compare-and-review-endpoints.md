# 0010 — Compare and review endpoints

## Question
How should Stage 2 expose version comparison and the human review workflow?

## Options tried
- Compare: reimplement comparison in the endpoint vs reuse Stage 1 compare_versions
- Decisions: decided_by from request body vs from the authenticated user
- Flag state on decision: leave open vs set status closed

## Result
Stage 1 compare_versions already has 10 unit tests; reimplementing would
duplicate logic. The decision maker's identity must come from the JWT, never
from the request body (handbook Page 4: "records decision, person and reason";
"must not accept a decision from a tool"). A recorded decision resolves the
flag, so status becomes closed.

## Choice
- GET /contracts/{id}/compare?from_version=&to_version= loads DB clauses for
  both versions, converts to Stage 1 Clause dataclasses, calls compare_versions,
  returns ClauseChangeOut list; 404 if contract or version missing; 401 no token
- POST /contracts/{id}/flags creates an open flag; clause_id must belong to
  the contract (400 otherwise)
- POST /flags/{id}/decisions: decided_by = current user email; sets flag
  status closed; 401 without token
- Every compare/flag/decision writes an AuditLog row (tool name recorded)
- No tool/agent endpoint exists for decisions (handbook Page 4: the agent has
  no approve tool)

## When to look again
- If flags need re-opening or multiple decisions per flag: change status logic
- If contract-level ACL lands: extend check_permission in all three endpoints
- If compare responses need human-readable diffs: add diff_summary fields
