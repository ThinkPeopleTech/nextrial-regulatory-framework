# BOUNDARY.md: Open Standard vs. Protected Implementation

**Status:** Published  
**Document:** BOUNDARY-001  
**Version:** 3.1  

---

## Purpose

This document defines the explicit boundary between:
- What is published as open standard in this repository (Apache 2.0)
- What is proprietary to NexTrial.ai and held as trade secret

---

## What Is Open (This Repository)

The following are published as open standard:

- Proof Certificate Specification (eight-property schema)
- Three-Gate Verification Architecture Specification
- Standing at Point of Use Specification and the use receipt schema
- RBQM Pre-Verification Layer Specification
- Continuous Learning Specification
- Site AI Utilization Disclosure Specification
- Regulatory Adapter Interface Contract
- Regulatory Mapping Tables (FDA, ANVISA, CDSCO, EU AI Act)
- Reference implementations (certificate generator, standing derivation)
- Validation Test Harness and Reference Test Cases

---

## What Is Protected (NexTrial.ai Proprietary)

The following are NOT included in this repository and are protected:

- Functional regulatory compliance adapter implementations
- The predictive eligibility layer (implementation internals)
- The lineage-memory subsystem (architecture and implementation)
- Internal protocol-structuring representations (implementation)
- Production deployment infrastructure
- Proprietary model artifacts (trained weights, adapters, and fine-tuning data)
- Proprietary regulatory rule sets embedded in functional adapters

---

## Licence

This open standard is published under Apache 2.0. See [LICENSE](LICENSE) for the
full terms. The protected implementations listed above are held as trade secrets
and are not licensed by this repository.

---

*The open standard is published under Apache 2.0. The protected implementations listed above remain proprietary to NexTrial.ai.*
