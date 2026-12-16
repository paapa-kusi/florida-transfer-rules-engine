# 0014 · Run the UF Physics II check in the student browser

## Context

UF requires an eligible Physics II lecture and its lab before transfer starting with the Spring 2027 application term for residential CLAS Computer Science. The existing evidence browser can show advice. It cannot apply that requirement to coursework the student selects. [UF Academic Advising Center](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/)

## Options considered

- Keep an evidence search and ask students to interpret the rule themselves.
- Serve a live verifier and expose student inputs to a server.
- Bundle the finite result space of the existing deterministic verifier and select a result offline.

## Hypothesis and decision

Test whether the offline form makes the correct scoped outcome available for each of the nine possible lecture and lab status pairs, compared with the evidence browser alone. Freeze expected outcomes from the official requirement before implementation. For each component, evaluate whether it is complete by transfer, known incomplete by transfer, or unknown. A known incomplete component decides the check. Otherwise an unknown component requires an abstention.

Require all nine browser results to match the reference, no network requests from the interaction, exact controlling IDs for decisions, graceful failure when evidence data is unavailable, and no increase in shipped source lines or uncompressed student-page assets. Run axe and layout checks at 390, 768, and 1440 px. This is an exhaustive release test over a finite input domain. It has no sampling interval or broader student accuracy claim.

Replace the metrics dashboard in the student page with links to the existing reports. Use the generated verifier output as the only decision source. Preserve application term, observed date, and publisher link. Expressly scope the input to a listed lecture and its corresponding lab. No identifying information, transcript upload, user-entered URLs, model calls, or per-student storage are required.

## Consequences

Students get an answer about a single prerequisite. The form does not establish institutional credit, sending-course equivalence, any other prerequisite, or admission. A new program or term needs separately admitted authority. Reports remain available in the repository.
