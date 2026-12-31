# 0008 — Upload pipeline design

## Question
How should document upload run the Stage 1 pipeline and persist results?

## Options tried
- One mega endpoint (create contract + upload in one call) vs two endpoints
- Background job queue vs synchronous pipeline in the request
- Reader pick by file extension vs content sniffing
- needs_hand_check storage: new column vs contracts.status

## Result
Two endpoints match the handbook Page 7 tables (contracts and documents are
separate). Stage 1 pipeline runs in ~ms for our file sizes; a queue adds
infrastructure for no current benefit. Extension-based reader selection is
simple and matches the Stage 1 reader interface. contracts.status already
carries the state flow (handbook Page 7: uploaded -> read -> extracted ->
in_review -> reviewed, plus failed / needs_hand_check).

## Choice
- POST /contracts creates the contract; POST /contracts/{id}/documents uploads
- Synchronous pipeline in the request via app/pipeline.py run_pipeline(path)
- Reader picked by extension (.txt / .pdf / .docx); unknown -> 400
- needs_hand_check -> contracts.status = "needs_hand_check", else "extracted"
- Idempotency: sha256(file) + contract_id -> same hash returns existing document
  (handbook Page 4: every action can be repeated safely)
- New different file -> version = max(version) + 1 (handbook Page 7: never
  overwrite an old version)
- Parent clause numbers mapped to DB clause ids in a second pass
- AuditLog row per upload (request_id, actor, tool, arguments_hash, duration_ms)
- python-multipart added for FastAPI UploadFile

## When to look again
- If files get large or the pipeline gets slow: move run_pipeline to a background
  queue (handbook Page 3 "Reading job" step)
- If content sniffing is needed (misnamed files): add magic-byte detection
- If contract-level ACL is needed: extend check_permission beyond roles
