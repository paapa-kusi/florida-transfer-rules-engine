# Blind Source-Evidence Method Note (`2026-12-06`)

- **Artifact**: [florida-results-blind-2026-12-06.json](file:///Users/paapakusi/.t3/worktrees/transfer-pathway/t3-5cd6d4f3-ee933a975f3df466/docs/florida-results-blind-2026-12-06.json)
- **Base Commit**: `5e1792366dd8448f05f50c87da04c36f1a7ff1b4` (detached in isolated worktree)
- **Observation Timestamp (UTC)**: `2026-12-06T06:44:26Z` (`as_of_observation_date: 2026-12-06`)
- **Blind-Lane Isolation**: Authored without opening `README.md`, `START.md`, evaluator code/outputs, prior fixtures, scores, or prior case labels. All student records are synthetic. No publisher full text or raw HTML/PDF bytes are committed to Git.

## Pathways & Scenario Coverage (11 Cases, 6 Variant Groups)

1. **UF CLAS Computer Science (Residential Transfer)** — 5 cases (`FL-BLIND-20261206-UFCS-01`..`05`):
   - Alternative named CLAS non-calculus physics track (`PHY 2053/L` + `PHY 2054/L`) with holistic non-guarantee (`UFCS-01`).
   - Partial course/lab missing (`PHY 2049` lecture without `PHY 2049L` lab) for Spring 2027 (`UFCS-02`).
   - Application-review stage boundary (<50% prerequisites graded at review) (`UFCS-03`).
   - All-attempts prerequisite GPA < 3.0 despite passing final attempts (`UFCS-04`).
   - Program/modality scope boundary: UF Online CS outside residential CLAS page (`UFCS-05`, `unknown_out_of_scope`).
2. **IRSC DirectConnect to UCF** — 6 cases (`FL-BLIND-20261206-IRSC-01`..`06`):
   - Pre-launch historical term (`Summer 2025`, before Fall 2025 partner entry) (`IRSC-01`).
   - Historical IRSC A.A. alumnus (May 2023 award) applying post-launch (`Spring 2027`) (`IRSC-02`).
   - Current-term IRSC A.S. disqualification under IRSC Legal Note (`Spring 2027`, current-terms-only) (`IRSC-03`).
   - Future-term IRSC A.S. (`Fall 2028`) temporal-scope unknown (`IRSC-04`, `unknown_temporal_limit`).
   - Program-scope boundary: UCF limited-access major vs university-level guarantee (`IRSC-05`).
   - Dual-enrollment concurrent HS diploma + IRSC A.A. FTIC classification (BOG Reg. 6.002, <12 post-HS credits, preferred term not guaranteed) (`IRSC-06`).

## Direct Public Source-Verification Receipts

| Source ID | URL | HTTP | Bytes | SHA-256 (prefix) | Readability | Current-Terms-Only |
|---|---|---:|---:|---|---|---|
| `SRC-UF-CLAS-PROSPECTIVE` | `https://www.advising.ufl.edu/clas-transfer-center/prospective-students/` | 200 | 134,082 | `6b31d60d1af12054` | HTML (readable) | Yes (except explicit Fall 2026 / Spring 2027+ Physics II note) |
| `SRC-IRSC-DC-PAGE` | `https://irsc.edu/direct-connect-to-ucf/` | 200 | 492,611 | `6c7a6dafc4eb2759` | HTML (readable) | Yes (Legal Note uses present-tense *"does not currently offer"*) |
| `SRC-UCF-DC-HOME` | `https://directconnect.ucf.edu/` | 200 | 48,469 | `6165f599ef292163` | HTML (readable) | Yes |
| `SRC-UCF-DC-FAQ` | `https://directconnect.ucf.edu/faq/` | 200 | 194,276 | `04da52a2bbea0bd1` | HTML (readable) | Yes |
| `SRC-IRSC-NEWS-2025-09-29` | `https://irsc.edu/news/indian-river-state-college-university-of-central-florida-partner-to-establish-transfer-agreement/` | 200 | 457,685 | `c62fa22b1d9419d2` | HTML (readable) | No (issuer-dated `2025-09-29`) |
| `SRC-UCF-NEWS-2025-10-20` | `https://www.ucf.edu/news/20-years-of-directconnect-to-ucf-making-college-possible-for-more-students/` | 200 | 108,795 | `c16d52fa0b59de88` | HTML (readable) | No (issuer-dated `2025-10-20`) |
| `SRC-IRSC-BOT-MIN-2025-08-26` | `https://irsc.edu/wp-content/uploads/2025/09/IRSC-August-26-2025-Board-Meeting-Minutes.pdf` | 200 | 975,752 | `7a573cb863dc1d7f` | Image-only PDF (0 chars) | N/A (unreadable without OCR) |
| `SRC-IRSC-BOT-MIN-2025-09-23` | `https://irsc.edu/wp-content/uploads/2025/11/IRSC-September-23-2025-Board-Meeting-Minutes.pdf` | 200 | 788,914 | `5562ac0ea17966bf` | Image-only PDF (0 chars) | N/A (unreadable without OCR) |
| `SRC-IRSC-BOT-MIN-2025-10-28` | `https://irsc.edu/wp-content/uploads/2026/02/IRSC-Board-Meeting-Minutes_October-28-2025.pdf` | 200 | 799,923 | `ef41eb0fc1fe747a` | Image-only PDF (0 chars) | N/A (unreadable without OCR) |
| `SRC-IRSC-BOT-AGENDAS-2025-09-10` | `https://irsc.edu/wp-content/uploads/2025/09/IRSC_September_23_2025_Board_Agenda.pdf` (+ Oct 28 agenda & June minutes) | 200 | 307,015 | `464b483ff1036356` | PDF (readable, 0 hits) | N/A (negative check) |

## Encounter & Access Gaps

- **IRSC Board of Trustees Minutes Readability Gap**: The Aug 26, Sept 23, and Oct 28, 2025 IRSC Board Meeting Minutes PDFs are publicly accessible (HTTP 200) but scanned image-only PDFs (0 extracted text characters via PDFKit). The machine-readable Sept 23 and Oct 28, 2025 agendas and June 2025 minutes contained 0 mentions of UCF or DirectConnect. Board ratification date therefore remains an explicit unknown; Fall 2025 launch is grounded in UCF Today (`2025-10-20`) and IRSC News (`2025-09-29`).
- **Source Conflict Noted**: IRSC's `2025-09-29` press release broadly mentions A.A. or A.S. degrees, whereas IRSC's Legal Note (`irsc.edu/direct-connect-to-ucf/`) explicitly discloses that IRSC does not currently offer any qualifying A.S. degree programs. Current-term A.S. cases defer to the specific Legal Note; future-term A.S. cases are marked `unknown_temporal_limit`.
