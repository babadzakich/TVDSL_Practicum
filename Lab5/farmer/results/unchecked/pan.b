	switch (t->back) {
	default: Uerror("bad return move");
	case  0: goto R999; /* nothing to undo */

		 /* CLAIM P4_finish_from_last_trip */
;
		;
		;
		;
		
	case 5: // STATE 13
		;
		p_restor(II);
		;
		;
		goto R999;

		 /* CLAIM P3_goal_stable */
;
		
	case 6: // STATE 1
		goto R999;
;
		;
		;
		
	case 8: // STATE 11
		goto R999;

	case 9: // STATE 20
		;
		p_restor(II);
		;
		;
		goto R999;

		 /* CLAIM P2_cabbage_safe */
;
		
	case 10: // STATE 1
		goto R999;

	case 11: // STATE 10
		;
		p_restor(II);
		;
		;
		goto R999;

		 /* CLAIM P1_goat_safe */
;
		
	case 12: // STATE 1
		goto R999;

	case 13: // STATE 10
		;
		p_restor(II);
		;
		;
		goto R999;

		 /* PROC Crossing */
	case 14: // STATE 3
		sv_restor();
		goto R999;
	case 15: // STATE 7
		sv_restor();
		goto R999;
	case 16: // STATE 11
		sv_restor();
		goto R999;
	case 17: // STATE 15
		sv_restor();
		goto R999;
;
		;
		
	case 19: // STATE 20
		;
		p_restor(II);
		;
		;
		goto R999;
	}

