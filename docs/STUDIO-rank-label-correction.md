Studio correction, 2026-12-14

Target installed package local_recovered_test, animation_board.py. Baseline SHA-256 1b4d77b95c2df50b6e56dc6feccc42135875b2fe98381c71b375eaadb7cddd2b; exact candidate SHA-256 d65aa4d4f2d38aaae0e84feac46b4431f241ce83f341d271745e4b8dc383da2d. Source reconstructed from revision-pinned Bridge reads and verified against baseline SHA-256. Replace only the builtins rank Entry list with:

```python
        award_text = module("achievements").AWARD_TEXT
        builtins = [
            Entry("award." + kind, award_text[kind][0], "Rank promotions", "award", kind)
            for kind in ("promoted", "prestige", "master", "immortal")
        ]
```

Current production labels: RECRUIT, OPERATOR, SPECIALIST, ELITE. Event keys and audio/animation routing unchanged. Manager session terminated; Bridge refused custom_patch for this recovery package. No installation performed. Resume via Manager after connectivity returns; recheck live source and exact preview before deployment. No manual copying or bypassing permission checks.
