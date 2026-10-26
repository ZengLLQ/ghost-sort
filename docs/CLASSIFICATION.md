# GhostSort Classification & Intelligence Pipeline

## 1. Six-Stage Classification Pipeline

GhostSort executes a multi-signal classification pipeline where each stage adds or refines verifiable evidence:

```
[Raw File on Disk]
        │
        ├──> Stage 1: Candidate Extension Inspection
        │
        ├──> Stage 2: Magic Byte Signature Verification
        │
        ├──> Stage 3: Sandboxed Content & Metadata Extraction
        │
        ├──> Stage 4: Prioritized Rules Engine Matching
        │
        ├──> Stage 5: Calibrated Confidence Scoring & Evidence Logging
        │
        └──> Stage 6: Destination Proposal & Review Requirement Flagging
```

## 2. Confidence Bands & Decision Policy

GhostSort maps internal confidence scores into three policy tiers:

| Band | Threshold | Decision Policy | User Action |
|------|-----------|-----------------|-------------|
| **High** | $\ge 0.85$ | Eligible for automated organization proposal | Can be bulk-applied |
| **Medium** | $0.50 \le c < 0.85$ | Ambiguous signals or single weak signal | Flagged for manual review |
| **Low** | $< 0.50$ | Insufficient evidence | Kept in `Unsorted / Unknown` |

## 3. Evidence Weighting

- **Signature Match**: $+0.30$ (Header magic bytes confirm expected container format).
- **Extension Match**: $+0.25$ (Extension matches rule condition).
- **Keyword Evidence**: $+0.45$ (Found relevant domain terminology in filename or document body).
- **Rule Priority Boost**: $+0.20$ (Configured rule conditions fully satisfied).
- **Signature Mismatch Penalty**: $-0.50$ (Magic bytes contradict file extension).

## 4. Explainability Principle

GhostSort never delivers a classification without evidence. Each `ClassificationResult` preserves:
- The exact matched rule name and ID.
- The list of contributing signals and weights.
- Alternative categories evaluated.
- Whether user review is required.
