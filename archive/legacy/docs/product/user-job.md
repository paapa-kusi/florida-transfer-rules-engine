# Check your next transfer step

“I’m planning a Florida transfer. Before I register, what should I complete or confirm for the destination and major I’m considering, and where can I verify it?”

A student should be able to enter a plan, identify their next action for one covered prerequisite, and open the official evidence from that result. The existing public landing emphasizes the evidence report, offers no full transfer-plan entry, and puts the status before an action. See the [baseline receipts](receipts.md).

## Student flow

1. Lead with **Check your next transfer step**. Show four labeled pickers and a course choice in the first step. Use **Transferring from**, **Transferring to**, **Intended major**, **Planned entry term**, and **Course or requirement to check**. On desktop keep the pickers and course together. On mobile stack them in the same order. Keep Evidence library and Case explorer discoverable from the page.
2. Use the originating school as planning context. Label supported course choices as UF requirements, such as **Physics II (PHY 2054) with corresponding lab** and **Physics II (PHY 2049) with corresponding lab**. Explain that UF must confirm how a sending-school course counts. A matching course code, Florida origin, or selected course does not establish equivalency or credit. Keep an honest way to indicate an unlisted school, program, term, or course and reach an unavailable result with a next step.
3. For University of Florida, residential CLAS Computer Science, and one covered Physics II choice, ask for separate affirmative confirmation of the **Spring 2027 UF application term**. The planned entry term is when the student expects to start. The application term is the term UF uses to scope the application. Show both labels plainly. Keep the check unavailable if the application term is different or unconfirmed, or the planned entry and confirmed scope appear inconsistent. The frozen browser table covers Spring 2027 only, even though the publisher words the rule as starting then.
4. Reveal **Physics II lecture** and **Corresponding Physics II lab** only once the plan is in scope. For each component ask whether it will be complete before transfer. Use the frozen inputs **Complete by transfer**, **Will be incomplete at transfer**, and **Not sure** independently. Keep the selected lecture and lab together. If unsure whether a sending-school course will count toward the UF requirement, use **Not sure** and confirm with UF. A missing component can still establish that the requirement will be incomplete.
5. On **Check prerequisite**, put the next action first. Follow it with **Prerequisite**, **Transfer credit**, and **Still to confirm**. Say UF determines admission in the persistent disclaimer and avoid any admission inference from the prerequisite result. Put the controlling links beside the prerequisite result. One activation from that result should reach official UF guidance, with the section and observation date visible before activation. Offer the evidence library as a secondary path.

Keep this disclaimer visible beside the plan and in the result flow, including empty and failure states. “Use this check for planning. UF determines course equivalency, transfer credit, and admission.” Use visible labels, native controls, visible keyboard focus, text for each state, and comfortable mobile targets. Keep any sticky elements clear of focused controls. Announce a submitted result once and clear stale results and citations whenever a relevant answer changes. Changing the course clears the lecture and lab responses.

## Next actions and state transitions

| Condition | First action | Result and recovery |
| --- | --- | --- |
| Initial or incomplete plan | Choose your schools, major, entry term, and course | If submitted, focus the first unanswered field and explain what to choose. No result carries over. |
| Supported plan, application term unconfirmed | Confirm the UF application term | Ask whether the application is for Spring 2027. Point to UF advising if unsure. Keep completion inputs hidden. |
| Both complete | Confirm with UF that your courses count | **Prerequisite** · Based on your answers, the Physics II requirement is met for this check. **Transfer credit** · UF has not evaluated your courses here. **Still to confirm** · Verify the sending-school lecture and corresponding lab with UF and review the other application requirements. |
| One or both incomplete | Plan to complete [lecture / corresponding lab / both] before transfer | **Prerequisite** · The reported missing component prevents completion. **Transfer credit** · Unverified. **Still to confirm** · Ask UF which courses satisfy the missing requirement. If the other component is unknown, call that out as well. |
| One or both uncertain and none incomplete | Confirm [lecture / lab / both] with your advisor | **Prerequisite** · Completion not established. **Transfer credit** · Unverified. **Still to confirm** · Identify the unknown components and ask about completion and applicability. |
| Complete plan outside frozen scope | Review the destination’s official transfer guidance | **Check unavailable for this plan**. Name the unsupported dimension and let the student revise it. For UF, link to the official advising page. For another destination, use a verified official link if available or describe how to find that institution’s transfer advising. |
| Missing or invalid frozen payload, unmatched or duplicate row, or bad controlling citations | Reopen the page with its companion files or use UF advising | **Check unavailable**. Preserve plan inputs when possible. Withhold any stale status or apparent proof. Make the official advising link usable if scripts fail. |
| Evidence library has no matches | Clear filters or browse all evidence | Keep the student plan intact and keep library emptiness independent of the prerequisite result. |

## Frozen evidence map and acceptance

The [student check write-up](../copilot/uf-student-check.md) documents the existing release and the [generated bundle](../../showcase/copilot/data.js) provides `globalThis.transferPilot.physics_check`. Look up the reported pair in that table after checking route scope. The browser bundle also includes `sources` and 68 `passages` for the evidence library. Library passages and its fixed accounting example do not supply credit answers for this route.

| Lecture / lab | Complete | Missing | Unknown |
| --- | --- | --- | --- |
| Complete | MET | NOT_MET | Completion not established |
| Missing | NOT_MET | NOT_MET | NOT_MET |
| Unknown | Completion not established | NOT_MET | Completion not established |

The registry pairs PHY 2054 with PHY 2054L and PHY 2049 with PHY 2049L. Keep the claim to one prerequisite, with scope University of Florida, residential College of Liberal Arts and Sciences Computer Science, Spring 2027 application. Determinate outcomes require both `UF-CLAS-CS-PHY2-SPRING2027-EFFECTIVE` and `UF-CLAS-CS-PREREQ-AND-LAB`, with the registered URL and observation date. Label these **Application-term rule** and **Physics II with lab**. Both appear in the Computer Science section and were observed December 6, 2026. The observation date records when the wording was seen. The publisher gives no publication date. The three abstentions carry no controlling result citations. A general policy link may help the student verify next steps and must be labeled as guidance. [UF Academic Advising Center, I Want to Apply to UF](https://www.advising.ufl.edu/clas-transfer-center/prospective-students/)

The builder should exercise all nine frozen pairs and both target course alternatives, confirm the unsupported and corrupted-evidence states with no determinate status, and check a Florida origin change for cleared stale output and no credit inference. Verify direct access via the existing `#student-check` anchor, one-click proof, keyboard operation, and no horizontal overflow at 390, 768, and 1440 CSS pixels. Record baseline and candidate observations separately.
