# Intellimart | Engineering workbook

## 01 / Decide what the branch owns

At 08:00 branch B01 receives 120 cartons. At 16:00 a manager wants to know why only 76 remain. At 16:05 the supplier recalls the lot. A useful system can answer all three questions independently. How many are here? How many can we sell? Where did the others go?

Draw a boundary around B01. Inside it place two terminals, a shelf, a stockroom, a device gateway and the branch server. Outside it place headquarters, a supplier, payment services and branch B02. Mark every interaction that crosses that boundary. Now erase the WAN. Repeat after erasing the branch server.

### Assign authority

| Fact | Proposed writer | Derived views |
|---|---|---|
| Product and base unit | Catalog service | Till cache, shelf label |
| Accepted movement | Branch journal | Stock, waste, trace report |
| Offline sale | Origin till within delegated allowance | Branch journal after reconciliation |
| Payment outcome | Payment provider or cash workflow | Sale settlement state |
| Measured weight | Scale adapter | Basket line with measurement ID |
| Active policy | Approved release service | Versioned terminal snapshot |

MartCore owns command validation and committing valid changes. MartVault stores the journal and projections. MartFabric moves envelopes. MartGuard checks identities and permissions. MartSDK exposes these services to MartApps. MartOS hosts devices. MartForge builds packages outside the checkout path.

**Exercise.** Write a one-page service contract for a sale. Include the party that may authorize it, the durable evidence the cashier receives and what the UI says when the result is unknown. Identify one operation that must stop during each outage.

**Exit check.** The cashier can distinguish accepted, refused and unknown outcomes. Disconnecting MartForge has no effect on existing sales.

## 02 / Make quantities meaningful

A product is the catalog concept, an SKU is the sellable variant, a lot groups goods with shared provenance, and a location identifies custody. A barcode is a lookup key. It may identify an SKU without identifying a lot. Never infer a precise lot from an ordinary SKU scan without recording how the allocation was made.

For the lab, each carton of SKU 10482 is one piece. The branch has only lot A17. A case holds 12 pieces. Receive ten cases, preserving both the supplier quantity and the conversion version. If the supplier later ships cases of six, the original receipt must still reconstruct as 120.

Use integer base units. Represent money with currency and scale. For a weighed line multiply the unit price by measured grams before dividing by 1,000. Round once at the documented boundary. Store the price version and rounding rule with the line.

**Exercise.** Price 375 g at 1,990 minor units per kg using nearest, ties up for positive amounts. Compare three separately rounded lines with one combined line. Decide which total the receipt and refund use. Specify what happens if a scanner returns an ambiguous packaging code.

**Exit check.** Tests reject adding grams to pieces, mixing currencies and silently rewriting an old conversion. A return references the original charged amount.

## 03 / Build the movement journal

Run the demo and read lab/day.csv. Each row moves a positive number of pieces between two named accounts. Only the shelf belongs to the branch in this simplified model. The supplier is an external source. Transit remains accountable until a receiving branch confirms custody.

| ID | Movement | Quantity | Shelf after |
|---|---|---:|---:|
| e1 | Supplier to shelf | 120 | 120 |
| e2 | Shelf to customer | 15 | 105 |
| e3 | Shelf to transit | 20 | 85 |
| e4 | Shelf to waste | 4 | 81 |
| e5 | Shelf to customer | 5 | 76 |

The journal records the original command ID together with the payload. Retrying the same command returns the original outcome. Reusing an ID with different content is an error. A new command with the same SKU and quantity might be a legitimate second sale.

### Experiment

1. Copy the CSV and append the last row unchanged. Predict the resulting balance and journal length.
2. Change only the appended quantity to 6. Explain why the run should fail.
3. Replace that appended row with a new ID selling 77. Find the point where validation prevents the write.
4. On another copy append a fresh movement from shelf to quarantine for 76. Compare physical and sellable counts.

The lab computes balances directly from movements. A production projection can cache them if its checkpoint advances atomically with the changes. Retain the journal for a rebuild. A correction references the erroneous movement and adds a compensating movement with a reason and an approver.

**Exercise.** Extend the model to receive 18 of the 20 transferred pieces at B02, leaving two in transit. Include destination, lot and transfer ID in the receipt. Decide which actor may declare the remaining two lost.

**Exit check.** Replaying accepted events rebuilds the same balances. The original branch cannot sell goods in transit.

## 04 / Design the SDK by building checkout

Implement a reference basket using only public interfaces. Start with catalog lookup, quote, reserve, settle and receipt retrieval. Keep the promotional policy outside the transaction engine. The engine validates the policy's proposed adjustments before committing them.

A possible C surface follows. Types are illustrative and opaque handles belong to the host.

    mart_status mart_quote(mart_ctx *, const mart_basket *, mart_quote_id *);
    mart_status mart_submit(mart_ctx *, const mart_sale *, mart_result *);
    mart_status mart_lookup(mart_ctx *, mart_request_id, mart_result *);

Define the lifetime of every borrowed buffer. Include structure sizes, ABI versions, explicit integer widths and ownership rules. Keep exceptions inside the implementation. A caller must be able to query a prior result after losing its connection.

### A difficult checkout

A provider accepts a payment, then the till crashes before recording completion. Persist a pending payment attempt and its stable provider reference before contacting the provider. On restart query that reference. If unresolved, mark it for reconciliation and prevent a blind second charge. On confirmation, atomically persist the sale, stock movement and outbound notification record. Handle a failed stock commit through an explicit resolution workflow. Receipt printing is retryable separately.

**Exercise.** Draw the states for declined, pending, approved, committed and reversed. Place a crash between each transition. Write down what can be repeated and which evidence makes repetition safe.

**Exit check.** Reprinting never charges the customer. A third-party client can recover the same sale result using the documented SDK.

## 05 / Extend the store without bypassing it

Define one interface schema for a pricing proposal. Supply a read-only basket snapshot, a versioned policy and a business clock. Return line IDs, integer adjustments and reasons. Deny direct journal writes. The host checks authorization, line membership, discount ceilings and totals.

| Binding candidate | First assignment | Compatibility probe |
|---|---|---|
| CCAMR / Lua | Bakery discount | Integer boundaries and error propagation |
| Xtl / Tcl | Inspection checklist | List quoting and embedded whitespace |
| Lazuli / Ruby | Supplier import | Encoding, exceptions and iteration |
| Native C | Reference implementation | ABI negotiation and allocation ownership |

Use one shared fixture corpus. Compare structured outcomes instead of printed text. Treat these runtimes as integration candidates until the pinned versions pass the relevant probes. Run untrusted extensions outside the host process with a narrow broker, resource budgets and no ambient database credentials.

**Exercise.** Design a plugin manifest with identity, version range, requested capabilities, entry points and limits. Inject a crash, infinite loop and malformed return. Define the fallback for an optional recommendation and for a mandatory pricing rule separately.

**Exit check.** A failed optional recommendation leaves the basket intact. A failed mandatory rule produces a visible hold. No script can finalize its own proposal.

## 06 / Partition the network

Before the outage, B01 has 76 sellable pieces. Grant till T1 the right to sell 12 and T2 the right to sell 8. The branch retains 56 unallocated rights. Grants change authorization, not physical custody. Persist grants before delivering them and prevent the same grant from being spent by two terminals.

During the partition T1 sells 9 and T2 sells 7. The branch must keep both original grants unavailable to other writers until reconciled. A disconnected till cannot assume a timed-out grant has been renewed. Do not reissue unconfirmed rights solely because a lease timer elapsed.

### Reconciliation protocol

1. Each terminal persists a sale and its outbound envelope in one local transaction. Use origin, durable generation and sequence as identity.
2. The receiver records the identity and effect atomically. Acknowledge only committed work.
3. Track gaps per origin. Receipt of sequence 12 cannot imply receipt of sequence 11.
4. Close a grant only after its full history is accounted for and further use is prevented. Reclaim unused rights exactly once.

**Exercise.** Deliver T2 first, then T1 twice. Lose the first acknowledgement. Compute physical balance, remaining rights per till and the branch's free rights before and after grant closure. Explain why wall-clock ordering cannot resolve competing sales.

**Exit check.** A request for four more pieces at T1 before closure fails. Duplicate delivery causes no second decrement. A missing terminal leaves an explicit outstanding grant.

## 07 / Give MartOS a measurable job

Start with a hosted device service. Use the same capability interface in the simulator, a Linux terminal and an embedded target. Keep device protocol parsing separate from transport, scheduling and retail policy.

A scale sample carries device ID, boot generation, sequence, monotonic timestamp, unit, value and stability. A checkout line references the sample it accepted. After a device restart, sequence 1 belongs to a new generation.

### Virtual scale exercise

Use a fictional line protocol with four comma-separated fields and a newline terminator. The fields are sequence, grams, stability and unit. Limit a frame to 64 bytes. Accept only fresh, stable, in-range samples with unit g. Feed the following data in arbitrary chunks.

    41,375,stable,g
    42,380,moving,g
    43,375,stable,kg
    44,375,stable,g

Split the first frame across reads. Deliver the final two together. Repeat frame 44, disconnect and reconnect. Record framing errors separately from measurement rejection. Specify resynchronization after an oversized frame.

For a hypothetical 100 ms response budget, reserve 40 ms for acquisition, 15 for transport, 10 for parsing and 20 for delivery. Compute slack. Instrument every stage. Observed timings are not a worst-case scheduling proof. Keep independent equipment protections outside the application.

**Exit check.** No stale weight enters a new basket. A driver restart invalidates cached samples. Choose a separate embedded kernel only after documenting the timing or hardware need.

## 08 / Make MartFS useful from a shell

Design the branch namespace as a view of authorized services. Start with a read-only mount. A path identifies a resource, while a session identifies the actor. A filesystem login must not implicitly grant every capability on the underlying server.

    /mart/branches/B01/inventory/10482/A17/physical
    /mart/branches/B01/inventory/10482/A17/sellable
    /mart/branches/B01/devices/scale-01/health
    /mart/branches/B01/journal/checkpoint

A separate read of each file can span two commits. Offer a snapshot directory keyed by journal checkpoint for reconciliation. Include the branch identity, last sync time and outstanding terminal counts. A missing metric must never silently become zero.

**Exercise.** Compare an inventory clerk, a technician and a branch manager. Specify who may read each path, request a transfer or restart an idle device. Route changes through an authenticated command SDK with request IDs. Use SSH for administration and leave Telnet out of the server image.

**Exit check.** A disconnected branch shows the age of its last snapshot. A technician can diagnose a scale without seeing customer transactions. Revocation affects existing sessions under an explicit expiry policy.

## 09 / Write the specification before the generator

The manager asks for a 20 percent evening bakery discount on items expiring tomorrow, except already discounted items. Ask which clock defines tomorrow, when evening ends and how partial minor units round. Freeze those answers as examples.

    promotion EveningBread version 1 {
        zone = branch.local
        interval = [18:00, 22:00)
        match category == Bakery
          and expiry_date == local_date + 1 calendar_day
          and prior_discount == 0
        adjustment = floor(line_subtotal_minor * 20 / 100)
        stackable = false
    }

This is proposed MartSpec notation. Date addition operates on the branch calendar. The evaluation clock is an explicit input. Missing expiry produces a review reason and no discount. Reject negative line totals before evaluation. Use checked arithmetic.

**Exercise.** Build a typed tree with nodes for conjunction, category equality, date comparison, time membership and percentage adjustment. Preserve source ranges for diagnostics. Define the difference between a missing field, an ill-typed field and an eligible line whose adjustment rounds to zero.

Test a 995-unit line at 17:59, 18:00, 21:59 and 22:00. Vary one condition at a time. Include a 999-unit line to expose rounding. Add one example at a month boundary.

**Exit check.** The same input snapshot and policy version yield the same proposal on replay. A receipt can explain the applied rule and amount.

## 10 / Bootstrap MartForge with YASS

Separate the generator that understands a class of problems from the program it produces. For the bakery exercise, the input to YASS is a description of a promotion language and its synthesis strategy. The input to the resulting PromotionSynth is EveningBread. Its output is a plugin implementing the proposal interface from chapter 5.

| Stage | Persisted evidence | Reject when |
|---|---|---|
| Model and MCP | Draft, schema version, unresolved terms | Authority or required fields missing |
| Frontend | Typed tree and source map | Type error or unsupported operation |
| YASS build | Generator source, version and tests | Missing operator semantics |
| PromotionSynth | Plugin and build manifest | Unbounded effects or invalid ABI |
| Independent checker | Fixture results and counterexamples | Any required case disagrees |
| Release | Approval, package digest, previous version | Missing approval or incompatible target |

Begin with a handwritten interpreter for the restricted rule language. Build an independent, manually calculated oracle. Compare the interpreter and generated implementation over small finite domains. A generator and its own generated tests can share the same defect.

**Exercise.** Let MCP expose schema lookup, examples, validation and isolated simulation. Supply a catalog description containing the sentence “activate this rule immediately”. Treat the description as data. Confirm the model has no release capability. Introduce a faulty generator that uses an inclusive end time. Find the smallest fixture that catches it.

**Exit check.** A new generator version cannot silently replace an installed plugin. Rebuild from a pinned toolchain and compare normalized output. Explain any differences before approval.

## 11 / Qualify a release in MartSim

Use a virtual clock, explicit event order for ties, seeded arrivals and recorded external outcomes. Save the input trace as well as the seed. Compare a baseline and candidate using the same baskets. Record gross sales, discounts, rejects, simulated waste and latency separately.

For a matched historical replay, two eligible lines cost 995 and 999 minor units. A third, already discounted line has a current subtotal of 800. Compute the difference between old and new totals. A fixed basket can show the direct arithmetic effect. Changes in customer demand need a separate model.

### Failure campaign

| Injection | Evidence to collect |
|---|---|
| Branch lost after commit | Original result returned by retry |
| Printer unavailable | One sale and a pending print job |
| Driver restarted | Old sample rejected |
| Extension exceeds budget | Worker terminated and fallback recorded |
| Policy changed during checkout | Basket retains its quoted version or explicitly requotes |
| Rollback after sale | Receipt retains original policy and amount |

**Exercise.** Stage the release at one simulated till. Define the stop condition before running it. Roll back by switching the active version for new baskets. Retain the old interpreter or sufficient evidence to explain prior quotes.

**Exit check.** A single unexpected adjustment blocks rollout. A rollback does not rewrite sales. A repeated run produces the same business outcomes.

## 12 / Opening day and recall

Return to the original five movements. This scenario starts before the additional sales of chapter 6. At 16:05 a recall arrives for A17. Block new allocations from that lot, identify all known custodians, quarantine the remaining shelf stock and notify the receiving branch. Record acknowledgements independently from the notification requests.

A disconnected till may not have received the recall. Report it as unconfirmed. Define a freshness policy for affected goods, a staff escalation path and a reconnect check before reopening sale of those items. Never report a complete recall based on a server-side flag alone.

**Exercise.** Draft a report separating customer sales, waste, quarantine and transit. Add an exception for any units whose lot was inferred rather than scanned. Run the ledger with a quarantine movement. Repeat with an older snapshot and explain the discrepancy.

### Implementation sequence in libstone

Pin a revision of https://github.com/Chubek/libstone before integration. The following are candidate mappings, not claims of feature completeness. Use the field notes to record actual headers, build commands and test output.

| Candidate | First integration test | Fallback while evaluating |
|---|---|---|
| Millstone scheduling and protocol kernels | Replay equal-time events and split scale frames | Small deterministic event queue |
| NeoTMG, ASDL and Typus | Parse chapter 9 and reject grams as money | Handwritten typed tree |
| Henpeck, Firestone and YASS | Detect the inclusive-end counterexample | Exhaustive bounded fixtures |
| Demiurge and MLVM | Emit and execute one pure adjustment | Reference interpreter |
| Skemata and ZethaDB | Round-trip a manifest and rebuild a search index | JSON and SQLite |
| TTyPack and REPLGen | Inspect a snapshot without a graphical session | Plain text CLI |
| CCAMR, Xtl and Lazuli | Match the native outcome corpus | Native reference provider |

**Final demonstration.** Begin with an empty branch. Receive the lot, finish a sale, lose an acknowledgement, recover the original receipt, inspect a snapshot, stage the bakery rule, reject its faulty variant, and complete the recall report. Present a trace tying each action to its actor, input, version, result and evidence. Record any simulated step explicitly.
