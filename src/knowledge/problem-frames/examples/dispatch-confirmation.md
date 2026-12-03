# Example: a museum's external courier pickup

This invented case illustrates reasoning; no contract here is a real provider
guarantee. A museum clerk asks our dispatch machine to arrange a loan-crate
pickup. An independently operated courier decides whether to accept the booking.
Booking acceptance is not evidence that the crate was physically collected.

The world includes the clerk, courier booking service and crate/collection
activity. Our dispatch application is the machine. The courier is a given
autonomous domain; the clerk controls the request. Our machine controls outbound
requests and status display; the courier controls booking decisions and reports.
Physical collection would require a separately agreed receipt and requirement.
A DDD Dispatch context or Booking aggregate would be a separate design decision.

## Candidate requirement and assumptions

R1 (proposed to museum owner): show confirmed only when the courier independently
accepted the same pickup. Until that evidence exists show waiting/unknown; show
rejected only on authoritative rejection. This promises neither eventual success
nor physical collection.

W1 (fictional courier API v1): submission acknowledgement means receipt for
processing, not acceptance. W2: authenticated decision reports identify the
request, decision revision and accepted/rejected outcome; accepted means a booking
was committed. W3: the protocol defines revision supersession and whether terminal
decisions may be revoked. Missing guarantees leave their interpretation unknown.
The courier owner must substantiate these assumptions with a versioned contract
and deployed observations; the museum owner must accept R1.

| Step | Controller and shared phenomenon | Machine may conclude | Required contract or evidence |
| --- | --- | --- | --- |
| Clerk requests pickup | Clerk controls crate/time request | User request exists | Authorized request record and agreed meaning |
| Submit q17 | Machine controls outbound bytes | Submission attempted; receipt still unknown | Correlated send trace; retain transport errors |
| Acknowledge q17 | Courier controls receipt acknowledgement | Received for processing; waiting | W1, authenticated correlated acknowledgement |
| Deadline passes | Machine observes local timer | Confirmation unknown, not rejection | Museum deadline policy; timer proves only local deadline elapsed, external decision may already exist |
| Accept q17 revision 3 | Courier controls acceptance | Confirmed if report is authoritative/current | W2/W3, sender identity, request/revision and raw report |
| Reject q17 | Courier controls rejection | Rejected under the decision contract | Same provenance/correlation checks and rejection reason |

A local queue publish, receipt-only HTTP success, mismatched crate report or old
revision cannot prove acceptance. If transmission fails before acknowledgement,
receipt itself is unknown. Retry safety needs the courier's duplicate-request
contract and a separate target design decision; this case authorizes no retry.

S1 (candidate specification): correlate requests and verified reports; retain
pending after receipt, unknown after timeout, and display confirmed/rejected only
under W2/W3. This is observable interface behaviour, not a broker/database choice.
A late acceptance after timeout may update the display under the accepted
reconciliation policy; it contradicts treating timeout as authoritative failure.

## Trace and change the guarantee

Trace R1 -> S1 -> W1/W2/W3. Planned evidence covers receipt-only acknowledgement
(waiting), silence past deadline (unknown), independent acceptance (confirmed),
rejection (rejected) and stale/mismatched reports (no false confirmation). Local
fixtures test our interpretation; actual external behaviour requires courier
reports and its deployed contract. Physical collection needs another evidence
source. None of these proposed cases is an executed result.

If API v2 removes decision reports and exposes only receipt, S1 cannot establish
confirmation. Return the feasibility gap: obtain a status query/manual independent
confirmation channel with an evidence contract, or ask the museum owner to accept
a receipt-only requirement and vocabulary. Do not rename waiting to confirmed.
If a decision within two minutes becomes required, that liveness claim needs a
courier guarantee and failure policy; a local timeout cannot supply it. Carry the
changed assumption to requirements and architecture before promising a mechanism.
