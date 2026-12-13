# Publication pseudocode

## Algorithm 1. Coverage-constrained paired score identification (Theorem 4)
Inputs: N>0 defined outcomes; released outcomes and paired issued intervals; unresolved compact interval supports and paired finite ordered intervals contained in those supports; alpha in (0,1); threshold c in [0,1]. Independently admissible completions. Output: sharp infimum and supremum, or infeasible.

1. Compute released covered count K_A and released paired score sum d. Set k=max(0,ceil(Nc)-K_A) (use exact rational arithmetic for decimal thresholds).
2. For each unresolved outcome, partition support at the prediction endpoints and support endpoints into singleton knots and open segments. For each feasible coverage state z in {0,1} of method A, compute the infimum and supremum of paired interval-score difference using endpoint limits. Do not include infeasible states.
3. For sign s in {+1,-1}, define cost a_iz as infimum of s times the score difference within state z (negative supremum when s=-1).
4. Select cheapest feasible state for each row, favoring z=1 on ties. Sum costs T and count covered states q. For every selected z=0 with feasible z=1, store nonnegative increment a_i1-a_i0.
5. Let h=max(0,k-q). If h exceeds the number of increments, return infeasible. Otherwise sort increments, add the h smallest to T.
6. Return s*(s*d+T)/N for each sign; +1 is lower endpoint and -1 upper endpoint.

Complexity O(R+U log(U+1)) time, O(U) additional memory. Open coverage-state cells may yield unattained limits. This is a conditional identification interval, not a confidence interval or evidence that the threshold is true.

## Algorithm 2. Unresolved-risk coverage control (Theorem 5)
Inputs: sequential defined outcomes with correct known supports, candidate intervals, alpha in [0,1], immutable uniquely linked numerical releases. Output: issued intervals. Initialize B=0 and empty reservation register. For groups, maintain separate B and issuance counts per known-at-issuance group.

For each issuance n in its group:
1. Process numerical release events strictly earlier than the current forecast origin, once each. If a reserved prediction is confirmed covered by its issued interval, decrement B and close the reservation. If confirmed missed, close the reservation but retain its charge as a confirmed miss. No charge change for unreserved intervals or status-only notifications. Update candidate state using stored candidate rather than issued override as applicable.
2. Compute candidate using eligible information. If it contains the known support, issue it without charge. Otherwise if B+1 <= floor(alpha*n), issue candidate, increment B and record reservation. Else issue full support without charge.
3. Store candidate and issued intervals and unique identifier for future feedback.

Invariant: actual cumulative misses <= B <= floor(alpha*n). With correct supports and defined outcomes, coverage of each issuance prefix is at least 1-alpha. No pointwise conditional or arbitrary retrospective subset guarantee. Use exact integer quota arithmetic for rational alpha. This is a safety wrapper, not a globally optimal online allocation algorithm.
