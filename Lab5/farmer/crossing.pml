/* FALSE is the left bank and TRUE is the right bank.
 * Compile with -DUNCHECKED=1 to allow trips into unsafe states. */
#ifndef UNCHECKED
#define UNCHECKED 0
#endif

bool farmer = false;
bool wolf = false;
bool goat = false;
bool cabbage = false;

#define goal (farmer && wolf && goat && cabbage)
#define wolf_danger ((wolf == goat) && (farmer != goat))
#define cabbage_danger ((goat == cabbage) && (farmer != goat))
#define last_trip_ready (!farmer && wolf && !goat && cabbage)
#define allowed(f,w,g,c) (UNCHECKED || ((f) == (g)) || (((w) != (g)) && ((c) != (g))))

active proctype Crossing() {
    do
    :: d_step {
        (!goal && allowed(!farmer, wolf, goat, cabbage));
        farmer = !farmer
    }
    :: d_step {
        (!goal && wolf == farmer && allowed(!farmer, !wolf, goat, cabbage));
        farmer = !farmer;
        wolf = !wolf
    }
    :: d_step {
        (!goal && goat == farmer && allowed(!farmer, wolf, !goat, cabbage));
        farmer = !farmer;
        goat = !goat
    }
    :: d_step {
        (!goal && cabbage == farmer && allowed(!farmer, wolf, goat, !cabbage));
        farmer = !farmer;
        cabbage = !cabbage
    }
    :: (goal)
    od
}

ltl P1_goat_safe { [] !wolf_danger }
ltl P2_cabbage_safe { [] !cabbage_danger }
ltl P3_goal_stable { [] (goal -> [] goal) }
ltl P4_finish_from_last_trip { [] (last_trip_ready -> <> goal) }
