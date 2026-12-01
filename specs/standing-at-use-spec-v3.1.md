# Standing at Point of Use Specification v3.1

**Repository:** nextrial-regulatory-framework
**Document:** SAU-SPEC-001
**Version:** 3.1
**Status:** Published
**Author:** Steven Thompson, NexTrial.ai
**Date:** December 2026
**Builds on:** [proof-certificate-spec-v3.md](proof-certificate-spec-v3.md) §6 and [continuous-learning-spec-v3.md](continuous-learning-spec-v3.md) §6
**AI-Assisted, Human Review Required**

> New in v3.1. This specification was written after the v3.0 framework paper and
> the public comment it accompanies. It adds to the paper; it does not change what
> the paper or the filing says. Where the two differ in wording, the paper governs
> everything it covers and this document governs the use-time check only.

---

## 1. Purpose

The framework proves a decision at the moment it is made, and it describes what
happens when the system or a referenced rule later changes: re-classify, notify,
request re-certification. That is a push model. It depends on a monitor noticing
the change and on a person acting on the notice.

It leaves one moment unspecified: the moment a signed artifact is **used**. A
package is signed on Monday. An amendment lands on Wednesday. Somebody exports
the package on Thursday. Whether the notice was read is not the question. The
question is whether Monday's signature still covers what is about to leave the
system.

This specification defines that check. A system that keeps signed regulated
artifacts is a **system of evidence**, and a system of evidence answers one
question every time an artifact is used: **does the sign-off still stand?**

---

## 2. Terms

| Term | Meaning |
|---|---|
| **Sign-off** | A named human's attestation, bound to the hash of the exact content attested. In certificate terms, Properties 6 and 7 sealed against a content hash. |
| **Change** | A later record that supersedes the signed content. The clearest example is a protocol amendment that produces a new version of a signed package. |
| **Use** | Any act that delivers the artifact outside the system or relies on it for a regulated purpose: export, submission, release to another system. |
| **Standing** | Whether the sign-off still covers the content at the moment of use. |
| **Use receipt** | The record written for one use attempt, whatever its outcome. |

---

## 3. The Rule: Standing Is Derived, Never Stored

Standing is computed at the moment of use, from the sealed record. It is not a
field on the certificate and it is not a flag set when a change arrives.

This matters for two reasons.

- **A stored flag can be wrong.** A flag is only as current as the process that
  sets it. If that process fails, the flag keeps saying "valid" and nothing shows
  the failure. A value derived from the record at read time cannot go stale,
  because it is never kept.
- **Sealed records stay sealed.** The certificate specification says that no field
  is modified after sealing. Marking a prior certificate as superseded would
  modify it. Under this rule nothing is overwritten: a change is a new record that
  points at the one it supersedes, and "superseded" is something a reader works
  out from the lineage.

**Requirement.** A conforming system must not persist a standing value and later
serve it as the answer to a use request. Each use attempt derives standing again.

---

## 4. Three Outcomes, No Score

Standing has exactly three values.

| Standing | Meaning | Required behaviour |
|---|---|---|
| **PRESERVED** | The sign-off is on record, the signed content is identified, and no later record supersedes it. | The artifact may be served. A use receipt is written first. |
| **DEFEATED** | A later record supersedes the signed content. The sign-off still proves what it proved; it does not cover the current content. | The artifact is refused. A use receipt is written naming the superseding record and the action required. |
| **UNRESOLVED** | The evidence needed to decide is missing, unreadable, or inconsistent. | The artifact is refused. A use receipt is written stating what could not be established. |

There is no fourth value and no numeric score. In particular there is no
"probably preserved".

**Fail closed.** UNRESOLVED is a refusal. A system that cannot read the lineage
does not know that nothing changed; it only knows that it cannot see. Absence of
evidence of a change is not evidence that no change happened.

**Defeat is not error.** A defeated sign-off was correct when it was given, and
its certificate remains a valid proof of what was true then. Defeat says only that
the signature does not reach the content now in front of it. The remedy is a new
review and a new sign-off on the current content, which starts a new record.

---

## 5. Deriving Standing

### 5.1 Minimum inputs

| Input | Content |
|---|---|
| **The artifact** | The hash of the content about to be used. |
| **The sign-off record** | Identifier, the named signer, the hash of the content that was signed, and the time the sign-off was recorded. |
| **The content lineage** | The append-only list of content records for this artifact. Each record carries an identifier, a content hash, a recorded time, and the identifier of the record it supersedes, if any. |

### 5.2 Procedure

A conforming derivation applies these steps in order and stops at the first that
decides the outcome.

1. If there is no sign-off record, or it lacks an identifier, a signed content
   hash, or a readable recorded time: **UNRESOLVED**.
2. If the content lineage is absent or cannot be read: **UNRESOLVED**.
3. If any lineage record is malformed, any record names a superseded record
   that is not in the lineage, or the supersession links form a cycle:
   **UNRESOLVED**.
4. If the signed content hash matches no lineage record, or matches more than one:
   **UNRESOLVED**.
5. If the artifact's hash differs from the signed content hash: the artifact is
   not the content that was signed. If the lineage shows the artifact's record
   descends from the signed record: **DEFEATED**, naming that record. Otherwise:
   **UNRESOLVED**.
6. If any lineage record supersedes the signed record, directly or through a
   chain: **DEFEATED**, naming the earliest such record.
7. Otherwise: **PRESERVED**.

The procedure is deterministic. Given the same three inputs it returns the same
standing, and an independent party holding the same records can re-run it.

A reference implementation is in
[reference/derive_standing.py](../reference/derive_standing.py).

### 5.3 Whole-artifact defeat

Defeat applies to the whole signed artifact. This specification does not define
partial standing, in which some parts of a package keep their sign-off after a
change to other parts. Part-level impact analysis is useful for telling a
reviewer where to look. It does not narrow the refusal.

---

## 6. The Use Receipt

Every use attempt writes one use receipt. A served export and a refused export
are recorded with the same care, because a refusal is evidence too: it shows that
the control operated, when, and why.

### 6.1 Content

| Field | Content |
|---|---|
| `receipt_id` | Unique identifier of this receipt. |
| `receipt_type` | `USE_SERVED` or `USE_REFUSED`. |
| `standing` | `PRESERVED`, `DEFEATED`, or `UNRESOLVED`, as derived for this attempt. |
| `artifact` | The content hash of what was requested. |
| `sign_off` | The sign-off identifier and signed content hash, or null when none could be established. |
| `basis` | The lineage records considered; the defeating record when defeated; the reason when unresolved. |
| `required_action` | What must happen before the artifact can be served. Null when served. |
| `parent_record_id` | The sign-off record this receipt is chained to, or null when none could be established. |
| `recorded_time` | When the receipt was written. |

The normative schema is
[reference/use-receipt.schema.json](../reference/use-receipt.schema.json).

### 6.2 Requirements

- **Append-only.** Receipts are inserted and never updated or deleted.
- **Chained.** A receipt names the sign-off record it was derived against, so the
  path from signature to every later use can be walked.
- **Consistent.** `USE_SERVED` appears only with `PRESERVED`. `DEFEATED` and
  `UNRESOLVED` appear only with `USE_REFUSED`.
- **No receipt, no delivery.** The receipt is written before the artifact is
  served. If the receipt cannot be written, nothing is delivered. This applies to
  refusals as well: a refusal that cannot be recorded is still a refusal, and the
  failure to record it is itself reported to the caller.
- **Every attempt.** A retry is a new attempt. It derives standing again and
  writes its own receipt. Repeating the request does not change the answer while
  the record is unchanged.

### 6.3 What the caller receives on refusal

A refusal is an answer, not a generic error. The caller receives the standing,
the superseding record when there is one, the action required, and the
identifier of the receipt already written.

---

## 7. Sources of Change

### 7.1 Specified in v3.1

One source of change is specified: **a later content record that supersedes the
signed content.** A protocol amendment that produces a new version of a signed
package is the working example.

### 7.2 Extension points

The framework names other things that can move underneath a signed decision
([continuous-learning-spec-v3.md](continuous-learning-spec-v3.md) §6). Each can be
added as a further input to the derivation without changing the three outcomes.

| Candidate source | What would defeat standing |
|---|---|
| Reference currency | A rule, standard, or procedure the certificate cited has been re-versioned. |
| State currency | The system state fingerprint at use differs from the certified one. |
| Delegation | The accountable organisation has withdrawn or narrowed the signer's authority (see §8). |

**Rule for extensions.** A source of change is in scope for a deployment only
when the accountable organisation declares it material to release. Once declared,
it is held to the same rule as the lineage: if the source cannot be read at the
moment of use, standing is UNRESOLVED.

A deployment states which sources it reads. A reader of a use receipt should
never have to guess what was and was not considered.

---

## 8. The Authority Boundary

This specification does not decide who is entitled to sign.

Signing authority is assigned by the organisation accountable for the artifact,
under its own responsibility assignments and delegation procedures. That
organisation may assign authority to whomever it chooses, and it answers for the
choice. A system of evidence records **who signed** and **exactly what they
signed**. It does not adjudicate whether that person's role was the right one.

This is a deliberate boundary, for two reasons.

- **Accountability stays where it belongs.** A system that ruled on entitlement
  would be taking a decision that belongs to the accountable organisation.
- **The record of entitlement lives elsewhere.** Delegation logs and authority
  matrices are kept in the organisation's own systems. A system of evidence that
  holds no copy cannot honestly claim to have checked one.

The one way delegation enters the derivation is the extension in §7.2: the
organisation keeps its delegation record in a system that can be read, and
declares it material to release. Whether and how that should be standardised is
an open question
([co-development/open-questions.md](../co-development/open-questions.md), Q9).

---

## 9. Admissibility Tests

As with the certificate, each requirement carries the inspection an auditor can
perform against it.

| Requirement | Admissibility test |
|---|---|
| Standing is derived | Given the sign-off record and the lineage as they stood at a receipt's recorded time, an auditor re-runs the derivation and obtains the standing the receipt states. |
| Fail closed | An auditor removes or corrupts a required input in a test copy and confirms the result is UNRESOLVED and the artifact is refused. |
| Every attempt recorded | For a sample of use attempts drawn from an independent log, an auditor finds one receipt per attempt, including refused attempts and retries. |
| No receipt, no delivery | An auditor makes the receipt store unavailable in a test environment and confirms nothing is delivered. |
| Refusal is specific | From a refusal receipt alone, an auditor can name the superseding record and the action required. |

---

## 10. Relationship to the Rest of the Framework

- **The certificate.** Nothing in the eight properties changes. The certificate
  remains the proof of the decision. The use receipt is a separate record about a
  later event.
- **The two clocks.** State currency and reference currency describe what can
  change. This specification says where those clocks are read with consequence:
  at the moment of use.
- **The change cascade.** Notification and re-certification remain valuable,
  because they tell people early. The use-time check is what holds if the
  notification is missed.
- **Immutability.** Section 3 resolves the wording in the certificate
  specification §6 that described a prior certificate as being "set to"
  superseded. Supersession is a relationship recorded on the new record.

---

## 11. What This Specification Does Not Claim

- It does not prevent a change. It prevents a signed artifact from being used as
  though no change had happened.
- It does not cover artifacts that were never signed. A draft has no sign-off to
  preserve or defeat, and a deployment decides separately how drafts are handled.
- It governs the system's own serving path. A party with direct access to the
  underlying storage is outside the control, and a deployment should state those
  residual paths plainly.
- It does not judge the quality of the review behind a sign-off, or the signer's
  entitlement to give it (§8).

---

## 12. Conformance

A system conforms to this specification when:

1. it derives standing at each use attempt by a procedure that gives the same
   results as §5.2 on the conformance fixtures;
2. every use attempt produces a receipt that validates against
   [reference/use-receipt.schema.json](../reference/use-receipt.schema.json);
3. it serves only on PRESERVED; and
4. it delivers nothing when the receipt cannot be written.

The fixtures are in
[validation/fixtures/standing/](../validation/fixtures/standing/) and run with
`python validation/run_tests.py --all`.

---

## 13. Related Work

The terms *standing*, *preserved*, *defeated*, and *unresolved* follow the
Temporal Standing vocabulary published by Tim Zlomke (Moral Clarity AI). This
specification is an independent application of that vocabulary to signed
clinical-trial artifacts. No endorsement or affiliation is implied in either
direction.

The underlying distinction between proof and legitimacy is from the v3.0
framework paper, §5.5.

---

## 14. Open Questions

1. **Delegation as a source of change.** Whether a withdrawn or narrowed
   delegation should defeat standing, and what record of delegation a system of
   evidence should be able to read
   ([open-questions.md](../co-development/open-questions.md), Q9).
2. **Partial standing.** Whether a signed package can keep standing for parts a
   change did not touch, and what evidence would make that safe.
3. **Use outside the system.** How standing can be checked by a recipient after
   the artifact has left the system that signed it.

---

## 15. Version History

| Version | Date | Changes |
|---|---|---|
| 3.1 | December 2026 | New. Standing derived at point of use; three outcomes with fail-closed handling; use receipts for served and refused attempts; one specified source of change with declared extension points; the authority boundary. |

---

*This specification is published under Apache 2.0. For the boundary between this
open standard and the NexTrial.ai production implementation, see
[BOUNDARY.md](../BOUNDARY.md).*
