# Changelog

All notable changes to the Regulatory Validation Framework are documented here.
The framework paper, [`papers/regulatory-validation-framework-v3.md`](papers/regulatory-validation-framework-v3.md),
is the source of truth; this changelog tracks the repository artifacts derived from it.

## [3.1.0] — December 2026

Standing at point of use, and a repository clean-up. This release was written
after the v3.0 framework paper and the public comment it accompanies. It adds to
them and changes nothing they say; the paper text is untouched.

### Added
- **`specs/standing-at-use-spec-v3.1.md`**: the check that runs when a signed
  artifact is used. Standing is derived at use time from the sealed record and is
  never stored. Three outcomes (PRESERVED, DEFEATED, UNRESOLVED), fail closed on
  missing or unreadable evidence, a use receipt for every attempt whether served
  or refused, and no delivery when the receipt cannot be written. One source of
  change is specified (a later record that supersedes the signed content), with
  declared extension points.
- **The authority boundary** (same spec, §8): the accountable organisation assigns
  signing authority; a system of evidence records who signed and exactly what they
  signed, and does not adjudicate entitlement.
- **`reference/use-receipt.schema.json`**: JSON Schema 2020-12 for the use receipt,
  with the outcome constraints encoded (only PRESERVED is served; DEFEATED names
  the superseding record; UNRESOLVED states what could not be established).
- **`reference/derive_standing.py`**: a runnable, clean-room reference derivation
  and a use-attempt function that enforces "no receipt, no delivery".
- **`validation/fixtures/standing/`**: 17 fixtures covering the three outcomes,
  the fail-closed cases, the receipt-store failure, and non-conforming receipts.
  `validation/validate.py` gains `check_use_receipt`; `run_tests.py --all` runs
  both fixture sets (31 in total).
- **Open question Q9**: delegation as a source of change.
- **`CITATION.cff`**, and a non-endorsement line covering conference presentation
  and consortium use.

### Changed
- **Gate 2 is specified technology-neutrally.** It is defined by what it must
  establish (a deterministic, reproducible, independently re-runnable structural
  check), not by a named proof assistant.
- **Proof certificate spec §6** no longer describes a prior certificate as being
  "set to" superseded, which contradicted immutability. Supersession is recorded
  on the new record and read from the lineage.
- **README.md** refreshed: system-of-evidence framing, the standing section, a
  corrected repository tree, and a pinned citation.
- **CONTRIBUTING.md** brought to v3.1; its open-question list now points at the
  single maintained list instead of carrying a stale copy.
- **BOUNDARY.md**: the protected implementations are described as trade secrets.
- Regulatory mapping tables and the adapter spec name Gate 1 by function
  ("Deterministic compliance verification") in place of an internal designation.

### Removed
- **`lean4/`** (the proof-assistant project and its property notes). The
  structural rules this repository can check are the schemas and the
  cross-property rules in `validation/validate.py`.
- **The patent notice** in `BOUNDARY.md` and the matching README sentence.
- **`setup.sh`**, the original scaffold script. It would have recreated placeholder
  stubs over published files.
- **`co-development/dominique-critique-response.md`** and
  **`assets/four-layer-stack-diagram.svg`**, both unfilled placeholders. The
  reviewer's contribution remains credited in `co-development/contributors.md`.
- The stale "pending" conference entry in `papers/README.md`.

### Note on history
- The v1 specifications are retained unchanged as superseded history and still
  mention the removed proof-assistant layer. The entries below describe the
  repository as it stood at each release.

## [3.0.0] — June 2026

FDA-Filing-Aligned Revision. Companion to NexTrial.ai's public comment on FDA
Docket No. FDA-2026-N-4390 (91 FR 23100). This release aligns the repository to
the v3.0 framework paper and the filing.

### Added
- **Framework paper** committed at `papers/regulatory-validation-framework-v3.md`
  as the canonical source of truth (`papers/README.md` points to it).
- **`specs/proof-certificate-spec-v3.md`** — the eight-property proof certificate,
  each property with its admissibility test; Property 4 four-part boundary
  statement; Property 5 named/versioned risk taxonomy; Property 7 ACCEPT/REJECT/ASK
  with challenge, mitigate-and-rerun, override rationale, and escalation
  destination; Property 8 evidence-not-substitution.
- **`specs/site-ai-utilization-disclosure-v3.md`** — two attestation levels.
- **`specs/rbqm-pre-verification-spec-v3.md`** — two-factor pre-gate binding the
  frozen class into Property 5 by taxonomy identifier `nxt-rbqm-risk-taxonomy@1.0`.
- **`specs/continuous-learning-spec-v3.md`** — state binding, predetermined change
  envelope, context of use, two-clocks model, and bi-temporal lineage (paper §5).
- **`reference/proof-certificate.schema.json`** — JSON Schema 2020-12 (artifact A),
  model-architecture-neutral, with the cross-property constraints encoded.
- **`reference/risk-taxonomy-v1.json`** — named, versioned taxonomy.
- **`reference/generate_certificate.py`** + `examples/` — runnable, clean-room
  certificate generator (artifact B).
- **`validation/validate.py`, `run_tests.py`, real fixtures, `test-harness-v3.md`**
  — architecture-neutral conformance checker (artifact C).
- **`lean4/ProofCertificate.lean`** + Lake project — the eight-property certificate
  type and structural properties; `lake build` succeeds.
- **`CODE_OF_CONDUCT.md`**, this `CHANGELOG.md`, and an EU AI Act Articles 9–14
  mapping section in the certificate spec.

### Changed
- **Proof certificate: four properties → eight**, numbered to match the paper and
  the filing exactly.
- **Attestation: three levels → two** (Level 1 qualified reviewer; Level 2
  responsible PI or delegated equivalent). No Level 3.
- **README.md** rewritten to the single v3 eight-property model; three spec
  filename mismatches fixed; README↔spec contradiction resolved.
- **Open questions** restructured and led by the encoding-certification question.

### Security / boundary
- Function-only redactions applied to `BOUNDARY.md`, `setup.sh`, `README.md`, and
  `regulatory-mappings/eu-ai-act.json`; the DRAFT / "do not publish" banner removed
  from `BOUNDARY.md`. A full-tree boundary scan returns zero hits.

### Superseded (retained for historical reference)
- `specs/proof-certificate-spec-v1.md`, `specs/site-ai-utilization-disclosure-v1.md`,
  `specs/rbqm-pre-verification-spec-v1.md`, `validation/test-harness-v1.md`,
  `lean4/proof-properties-v1.md`.

## [1.0.0] — May 2026
- Initial specification set: four-property proof certificate, three-gate
  architecture, RBQM pre-verification, site AI utilization disclosure, adapter
  interface, regulatory mappings, Lean4 type definitions, validation harness.
