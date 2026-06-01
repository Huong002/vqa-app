# Draft: VQA Spatial Pipeline — Prompt Engineering Path

## Requirements (confirmed)
- Build full 3-stage VQA pipeline using the existing codebase
- Stage 1: YOLOv11 (exists) + Depth-Anything-V2 (new) + Shapely spatial predicates (new)
- Stage 2: DASG-CS construction + ConceptNet commonsense + Visual Genome knowledge base
- Stage 3: Qwen2.5-0.5B with structured S_prompt (prompt engineering, NO fine-tuning)
- Keep existing frontend (Next.js) intact
- Keep existing API endpoints intact
- Replace MockVQAService + YOLOVQAService with a unified VQAService

## Technical Decisions
- **LLM**: Qwen2.5-0.5B (already downloaded, tokenizer ready) — prompt engineering approach
- **Depth**: Depth-Anything-V2 via HuggingFace `transformers` (setfit/depth-anything-v2-base)
- **Spatial**: Shapely for geometric spatial predicates from YOLO bounding boxes
- **Commonsense**: ConceptNet REST API (api.conceptnet.io) — no local DB needed initially
- **Knowledge**: Visual Genome dataset subset (pre-downloaded scene graph data)
- **Pipeline**: Sequential 3-stage pipe with structured S_prompt → Qwen2.5 inference
- **No training/GPU needed** for inference (Qwen2.5-0.5B runs on CPU adequately)

## Research Findings
- Qwen2.5-0.5B: tokenizer and config.json exist, but model safetensors/weights are NOT present in the models/qwen2.5-0.5b/ directory
- YOLO11n: working, pre-integrated
- scene_graphs.jsonl: ~131KB, contains 500+ scene graph entries with spatial predicates (depth=0.00 for all)
- ConceptNet API: free, rate-limited, no API key needed for basic queries
- Depth-Anything-V2: available on HuggingFace, ~800MB model, requires `transformers` + `safetensors`
- Visual Genome: can be used via pre-processed scene graph files (not raw images for this use case)

## Open Questions
- Should we download Qwen2.5-0.5B full weights or use a different small LLM (e.g., Phi-3-mini, TinyLlama)?
- GPU available for inference or strictly CPU?
- Should ConceptNet queries be cached locally?
- Vietnamese support: keep or drop for Stage 2-3 pipeline?

## Scope Boundaries
- INCLUDE:
  - Depth-Anything-V2 integration
  - Shapely spatial predicate computation
  - ConceptNet commonsense client
  - Visual Genome scene graph knowledge store
  - Structured S_prompt builder
  - Qwen2.5 inference integration
  - New unified VQAService replacing mock/yolo services
  - Config system updates
  - Requirements.txt updates
  - Module-level tests
- EXCLUDE:
  - Fine-tuning or training any model
  - Frontend changes (existing UI works)
  - API endpoint changes (same interface)
  - Large dataset downloads (use API/lightweight where possible)
  - Production deployment (dev/demo focus)
