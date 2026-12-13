# Helwan Blocks 2.0

Falling-blocks game for Helwan Linux (pygame, no extra assets).

Run: `python3 hel-block-game/main.py` (needs `python-pygame`; optional `python-arabic-reshaper` + `python-bidi` for the Arabic UI)

Highlights: SRS rotation with wall kicks, DAS/ARR, lock delay, 7-bag, hold, 5 next, ghost,
T-Spin / Back-to-Back / Combo / Perfect Clear scoring, OVERDRIVE meter (slow-mo + x2 score),
5 modes (Marathon, Sprint 40, Ultra, Kernel Panic, Daily seed), 4 themes, particles and screen shake,
synthesised SFX, 12 achievements, lifetime stats, EN/AR, mouse + keyboard menus.

Keys: arrows move, Down soft drop, Up/X rotate, Z counter-clockwise, A 180, Space hard drop,
C/Shift hold, V overdrive, Esc/P pause, M mute, F11 fullscreen.

Save data: ~/.local/share/helwan-blocks/save.json (old high scores are imported automatically).
Tests: python3 tests/test_engine.py
