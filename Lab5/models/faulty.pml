/* One d_step = one edge of the P09 graph, including self-loops.
 * No fairness. Global initialization creates no extra transition.
 * Requires Spin with NXT; compile pan with -DNOREDUCE.
 */
mtype = { s0, s1, s2, s3 };
mtype state = s0;
#define idle (state == s0)
#define req (state == s1)
#define ack (state == s2)
#define error (state == s3)

active proctype Protocol() {
    do
    :: d_step { (state == s0); state = s1 }
    :: d_step { (state == s1); state = s1 }
    :: d_step { (state == s1); state = s2 }
    :: d_step { (state == s1); state = s3 }
    :: d_step { (state == s2); state = s0 }
    :: d_step { (state == s3); state = s3 }
    od
}

ltl P1_no_error { [] !error }
ltl P2_ack_then_idle { [] (ack -> X idle) }
ltl P3_idle_then_req { [] (idle -> X req) }
ltl P4_response { [] (req -> <> ack) }
ltl P5_recurring_ack { [] <> ack }
