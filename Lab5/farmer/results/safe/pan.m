#define rand	pan_rand
#define pthread_equal(a,b)	((a)==(b))
#if defined(HAS_CODE) && defined(VERBOSE)
	#ifdef BFS_PAR
		bfs_printf("Pr: %d Tr: %d\n", II, t->forw);
	#else
		cpu_printf("Pr: %d Tr: %d\n", II, t->forw);
	#endif
#endif
	switch (t->forw) {
	default: Uerror("bad forward move");
	case 0:	/* if without executable clauses */
		continue;
	case 1: /* generic 'goto' or 'skip' */
		IfNotBlocked
		_m = 3; goto P999;
	case 2: /* generic 'else' */
		IfNotBlocked
		if (trpt->o_pm&1) continue;
		_m = 3; goto P999;

		 /* CLAIM P4_finish_from_last_trip */
	case 3: // STATE 1 - _spin_nvr.tmp:36 - [((!(!((((!(farmer)&&wolf)&&!(goat))&&cabbage)))&&!((((farmer&&wolf)&&goat)&&cabbage))))] (0:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[4][1] = 1;
		if (!(( !( !(((( !(((int)now.farmer))&&((int)now.wolf))&& !(((int)now.goat)))&&((int)now.cabbage))))&& !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage))))))
			continue;
		_m = 3; goto P999; /* 0 */
	case 4: // STATE 8 - _spin_nvr.tmp:41 - [(!((((farmer&&wolf)&&goat)&&cabbage)))] (0:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported8 = 0;
			if (verbose && !reported8)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported8 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported8 = 0;
			if (verbose && !reported8)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported8 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[4][8] = 1;
		if (!( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))))
			continue;
		_m = 3; goto P999; /* 0 */
	case 5: // STATE 13 - _spin_nvr.tmp:43 - [-end-] (0:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported13 = 0;
			if (verbose && !reported13)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported13 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported13 = 0;
			if (verbose && !reported13)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported13 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[4][13] = 1;
		if (!delproc(1, II)) continue;
		_m = 3; goto P999; /* 0 */

		 /* CLAIM P3_goal_stable */
	case 6: // STATE 1 - _spin_nvr.tmp:21 - [((!(!((((farmer&&wolf)&&goat)&&cabbage)))&&!((((farmer&&wolf)&&goat)&&cabbage))))] (8:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[3][1] = 1;
		if (!(( !( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage))))&& !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage))))))
			continue;
		/* merge: assert(!((!(!((((farmer&&wolf)&&goat)&&cabbage)))&&!((((farmer&&wolf)&&goat)&&cabbage)))))(0, 2, 8) */
		reached[3][2] = 1;
		spin_assert( !(( !( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage))))&& !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage))))), " !(( !( !((((farmer&&wolf)&&goat)&&cabbage)))&& !((((farmer&&wolf)&&goat)&&cabbage))))", II, tt, t);
		/* merge: .(goto)(0, 9, 8) */
		reached[3][9] = 1;
		;
		_m = 3; goto P999; /* 2 */
	case 7: // STATE 4 - _spin_nvr.tmp:22 - [(!(!((((farmer&&wolf)&&goat)&&cabbage))))] (0:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported4 = 0;
			if (verbose && !reported4)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported4 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported4 = 0;
			if (verbose && !reported4)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported4 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[3][4] = 1;
		if (!( !( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage))))))
			continue;
		_m = 3; goto P999; /* 0 */
	case 8: // STATE 11 - _spin_nvr.tmp:27 - [(!((((farmer&&wolf)&&goat)&&cabbage)))] (16:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported11 = 0;
			if (verbose && !reported11)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported11 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported11 = 0;
			if (verbose && !reported11)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported11 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[3][11] = 1;
		if (!( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))))
			continue;
		/* merge: assert(!(!((((farmer&&wolf)&&goat)&&cabbage))))(0, 12, 16) */
		reached[3][12] = 1;
		spin_assert( !( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))), " !( !((((farmer&&wolf)&&goat)&&cabbage)))", II, tt, t);
		/* merge: .(goto)(0, 17, 16) */
		reached[3][17] = 1;
		;
		_m = 3; goto P999; /* 2 */
	case 9: // STATE 20 - _spin_nvr.tmp:32 - [-end-] (0:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported20 = 0;
			if (verbose && !reported20)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported20 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported20 = 0;
			if (verbose && !reported20)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported20 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[3][20] = 1;
		if (!delproc(1, II)) continue;
		_m = 3; goto P999; /* 0 */

		 /* CLAIM P2_cabbage_safe */
	case 10: // STATE 1 - _spin_nvr.tmp:12 - [(!(!(((goat==cabbage)&&(farmer!=goat)))))] (6:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[2][1] = 1;
		if (!( !( !(((((int)now.goat)==((int)now.cabbage))&&(((int)now.farmer)!=((int)now.goat)))))))
			continue;
		/* merge: assert(!(!(!(((goat==cabbage)&&(farmer!=goat))))))(0, 2, 6) */
		reached[2][2] = 1;
		spin_assert( !( !( !(((((int)now.goat)==((int)now.cabbage))&&(((int)now.farmer)!=((int)now.goat)))))), " !( !( !(((goat==cabbage)&&(farmer!=goat)))))", II, tt, t);
		/* merge: .(goto)(0, 7, 6) */
		reached[2][7] = 1;
		;
		_m = 3; goto P999; /* 2 */
	case 11: // STATE 10 - _spin_nvr.tmp:17 - [-end-] (0:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported10 = 0;
			if (verbose && !reported10)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported10 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported10 = 0;
			if (verbose && !reported10)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported10 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[2][10] = 1;
		if (!delproc(1, II)) continue;
		_m = 3; goto P999; /* 0 */

		 /* CLAIM P1_goat_safe */
	case 12: // STATE 1 - _spin_nvr.tmp:3 - [(!(!(((wolf==goat)&&(farmer!=goat)))))] (6:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported1 = 0;
			if (verbose && !reported1)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported1 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[1][1] = 1;
		if (!( !( !(((((int)now.wolf)==((int)now.goat))&&(((int)now.farmer)!=((int)now.goat)))))))
			continue;
		/* merge: assert(!(!(!(((wolf==goat)&&(farmer!=goat))))))(0, 2, 6) */
		reached[1][2] = 1;
		spin_assert( !( !( !(((((int)now.wolf)==((int)now.goat))&&(((int)now.farmer)!=((int)now.goat)))))), " !( !( !(((wolf==goat)&&(farmer!=goat)))))", II, tt, t);
		/* merge: .(goto)(0, 7, 6) */
		reached[1][7] = 1;
		;
		_m = 3; goto P999; /* 2 */
	case 13: // STATE 10 - _spin_nvr.tmp:8 - [-end-] (0:0:0 - 1)
		
#if defined(VERI) && !defined(NP)
#if NCLAIMS>1
		{	static int reported10 = 0;
			if (verbose && !reported10)
			{	int nn = (int) ((Pclaim *)pptr(0))->_n;
				printf("depth %ld: Claim %s (%d), state %d (line %d)\n",
					depth, procname[spin_c_typ[nn]], nn, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported10 = 1;
				fflush(stdout);
		}	}
#else
		{	static int reported10 = 0;
			if (verbose && !reported10)
			{	printf("depth %d: Claim, state %d (line %d)\n",
					(int) depth, (int) ((Pclaim *)pptr(0))->_p, src_claim[ (int) ((Pclaim *)pptr(0))->_p ]);
				reported10 = 1;
				fflush(stdout);
		}	}
#endif
#endif
		reached[1][10] = 1;
		if (!delproc(1, II)) continue;
		_m = 3; goto P999; /* 0 */

		 /* PROC Crossing */
	case 14: // STATE 3 - crossing.pml:20 - [D_STEP20]
		if (!(boq == -1 && ( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&((0||( !(((int)now.farmer))==((int)now.goat)))||((((int)now.wolf)!=((int)now.goat))&&(((int)now.cabbage)!=((int)now.goat)))))))
			continue;

		reached[0][3] = 1;
		reached[0][t->st] = 1;
		reached[0][tt] = 1;

		if (TstOnly) return 1;

		sv_save();
		S_000_0: /* 2 */
		if (!(( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&((0||( !(((int)now.farmer))==((int)now.goat)))||((((int)now.wolf)!=((int)now.goat))&&(((int)now.cabbage)!=((int)now.goat)))))))
			Uerror("block in d_step seq");
S_001_0: /* 2 */
		now.farmer =  !(((int)now.farmer));
#ifdef VAR_RANGES
		logval("farmer", ((int)now.farmer));
#endif
		;
		goto S_017_0;
S_017_0: /* 1 */

#if defined(C_States) && (HAS_TRACK==1)
		c_update((uchar *) &(now.c_state[0]));
#endif
		_m = 3; goto P999;

	case 15: // STATE 7 - crossing.pml:24 - [D_STEP24]
		if (!(boq == -1 && (( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&(((int)now.wolf)==((int)now.farmer)))&&((0||( !(((int)now.farmer))==((int)now.goat)))||(( !(((int)now.wolf))!=((int)now.goat))&&(((int)now.cabbage)!=((int)now.goat)))))))
			continue;

		reached[0][7] = 1;
		reached[0][t->st] = 1;
		reached[0][tt] = 1;

		if (TstOnly) return 1;

		sv_save();
		S_003_0: /* 2 */
		if (!((( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&(((int)now.wolf)==((int)now.farmer)))&&((0||( !(((int)now.farmer))==((int)now.goat)))||(( !(((int)now.wolf))!=((int)now.goat))&&(((int)now.cabbage)!=((int)now.goat)))))))
			Uerror("block in d_step seq");
S_004_0: /* 2 */
		now.farmer =  !(((int)now.farmer));
#ifdef VAR_RANGES
		logval("farmer", ((int)now.farmer));
#endif
		;
S_005_0: /* 2 */
		now.wolf =  !(((int)now.wolf));
#ifdef VAR_RANGES
		logval("wolf", ((int)now.wolf));
#endif
		;
		goto S_017_0; /* ';' */

#if defined(C_States) && (HAS_TRACK==1)
		c_update((uchar *) &(now.c_state[0]));
#endif
		_m = 3; goto P999;

	case 16: // STATE 11 - crossing.pml:29 - [D_STEP29]
		if (!(boq == -1 && (( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&(((int)now.goat)==((int)now.farmer)))&&((0||( !(((int)now.farmer))== !(((int)now.goat))))||((((int)now.wolf)!= !(((int)now.goat)))&&(((int)now.cabbage)!= !(((int)now.goat))))))))
			continue;

		reached[0][11] = 1;
		reached[0][t->st] = 1;
		reached[0][tt] = 1;

		if (TstOnly) return 1;

		sv_save();
		S_007_0: /* 2 */
		if (!((( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&(((int)now.goat)==((int)now.farmer)))&&((0||( !(((int)now.farmer))== !(((int)now.goat))))||((((int)now.wolf)!= !(((int)now.goat)))&&(((int)now.cabbage)!= !(((int)now.goat))))))))
			Uerror("block in d_step seq");
S_008_0: /* 2 */
		now.farmer =  !(((int)now.farmer));
#ifdef VAR_RANGES
		logval("farmer", ((int)now.farmer));
#endif
		;
S_009_0: /* 2 */
		now.goat =  !(((int)now.goat));
#ifdef VAR_RANGES
		logval("goat", ((int)now.goat));
#endif
		;
		goto S_017_0; /* ';' */

#if defined(C_States) && (HAS_TRACK==1)
		c_update((uchar *) &(now.c_state[0]));
#endif
		_m = 3; goto P999;

	case 17: // STATE 15 - crossing.pml:34 - [D_STEP34]
		if (!(boq == -1 && (( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&(((int)now.cabbage)==((int)now.farmer)))&&((0||( !(((int)now.farmer))==((int)now.goat)))||((((int)now.wolf)!=((int)now.goat))&&( !(((int)now.cabbage))!=((int)now.goat)))))))
			continue;

		reached[0][15] = 1;
		reached[0][t->st] = 1;
		reached[0][tt] = 1;

		if (TstOnly) return 1;

		sv_save();
		S_011_0: /* 2 */
		if (!((( !((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage)))&&(((int)now.cabbage)==((int)now.farmer)))&&((0||( !(((int)now.farmer))==((int)now.goat)))||((((int)now.wolf)!=((int)now.goat))&&( !(((int)now.cabbage))!=((int)now.goat)))))))
			Uerror("block in d_step seq");
S_012_0: /* 2 */
		now.farmer =  !(((int)now.farmer));
#ifdef VAR_RANGES
		logval("farmer", ((int)now.farmer));
#endif
		;
S_013_0: /* 2 */
		now.cabbage =  !(((int)now.cabbage));
#ifdef VAR_RANGES
		logval("cabbage", ((int)now.cabbage));
#endif
		;
		goto S_017_0; /* ';' */

#if defined(C_States) && (HAS_TRACK==1)
		c_update((uchar *) &(now.c_state[0]));
#endif
		_m = 3; goto P999;

	case 18: // STATE 16 - crossing.pml:39 - [((((farmer&&wolf)&&goat)&&cabbage))] (0:0:0 - 1)
		IfNotBlocked
		reached[0][16] = 1;
		if (!((((((int)now.farmer)&&((int)now.wolf))&&((int)now.goat))&&((int)now.cabbage))))
			continue;
		_m = 3; goto P999; /* 0 */
	case 19: // STATE 20 - crossing.pml:41 - [-end-] (0:0:0 - 1)
		IfNotBlocked
		reached[0][20] = 1;
		if (!delproc(1, II)) continue;
		_m = 3; goto P999; /* 0 */
	case  _T5:	/* np_ */
		if (!((!(trpt->o_pm&4) && !(trpt->tau&128))))
			continue;
		/* else fall through */
	case  _T2:	/* true */
		_m = 3; goto P999;
#undef rand
	}

