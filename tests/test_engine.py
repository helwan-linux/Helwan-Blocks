import sys, random; sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'hel-block-game'))
from engine import *

# 1. shapes sane
for k in KINDS:
    for s in SHAPES[k]: assert len(set(s))==4
assert SHAPES["I"][1]==tuple(sorted([(0,2),(1,2),(2,2),(3,2)]))
assert SHAPES["T"][1]==tuple(sorted([(0,1),(1,1),(1,2),(2,1)]))

# 2. line clear + tetris scoring
g=Game(seed=1); 
for r in range(ROWS-4,ROWS):
    for c in range(COLS-1): g.board.g[r][c]=1
g.piece=Piece("I"); g.piece.rot=1; g.piece.c=7; g.piece.r=ROWS-4-0  # vertical I at col 9, rows r..r+3
g.piece.r=ROWS-4
g.hard_drop()
assert g.lines==4 and g.stats["tetrises"]==1, (g.lines,g.stats)
assert g.score>=800, g.score
assert g.board.empty() and g.stats["pcs"]==1
print("tetris+PC ok, score",g.score)

# 3. T-spin double (classic TSD setup)
g=Game(seed=2)
b=g.board.g
# bottom two rows: filled except a T-slot
for c in range(COLS): b[ROWS-1][c]=1
for c in range(COLS): b[ROWS-2][c]=1
for c in (3,4,5): b[ROWS-1][c]=0
b[ROWS-2][3]=0; b[ROWS-2][5]=0; b[ROWS-2][4]=0
# overhang: make row-3 have blocks at col 3 and 5 corners? simpler: direct detection test
g.piece=Piece("T"); g.piece.rot=2; g.piece.r=ROWS-3; g.piece.c=3
for rc in [(ROWS-3,3),(ROWS-3,5),(ROWS-1,3),(ROWS-1,5)]: g.board.g[rc[0]][rc[1]]=1
g.last_rot=True; g.kick_idx=0
assert g._tspin()=="full", g._tspin()
g.piece.rot=0   # pointing up: front corners (19,3),(19,5); make b empty -> mini
g.board.g[ROWS-3][5]=0
assert g._tspin()=="mini", g._tspin()
g.kick_idx=4
assert g._tspin()=="full"
g.last_rot=False
assert g._tspin()=="none"
print("tspin ok")

# 4. wall kick: I vertical against wall
g=Game(seed=3); g.piece=Piece("I"); g.piece.rot=1; g.piece.c=-2+0; 
g.piece.c=7; g.piece.r=5
assert g.rotate(1)  # kicks should find a spot
print("kick ok", g.piece.rot, g.piece.c)

# 5. lock delay + resets cap
g=Game(seed=4)
for _ in range(60): g.update(16)
print("level",g.level,"piece r",g.piece.r)

# 6. bot fuzz for every mode
def bot_play(mode, steps, seed):
    g=Game(mode=mode, seed=seed, das=100, arr=0)
    rnd=random.Random(seed)
    for i in range(steps):
        if g.state!="playing": break
        a=rnd.random()
        if a<.2: g.press("left")
        elif a<.4: g.press("right")
        elif a<.5: g.release("left"); g.release("right")
        elif a<.6: g.rotate(rnd.choice([1,-1,2]))
        elif a<.68: g.do_hold()
        elif a<.72: g.overdrive()
        elif a<.8: g.press("soft")
        elif a<.85: g.release("soft")
        elif a<.97: g.hard_drop()
        g.update(rnd.choice([8,16,16,33,100,400]))
        # invariants
        assert g.board.free(g.piece.cells()) or g.state!="playing"
        assert all(len(r)==COLS for r in g.board.g) and len(g.board.g)==ROWS
        g.events.clear()
    return g
ends={}
for mode in MODES:
    for s in range(40):
        g=bot_play(mode,3000,s)
        ends[(mode,g.state)]=ends.get((mode,g.state),0)+1
print(ends)

# 7. sprint completes
g=Game(mode="sprint",seed=1)
g.lines=39
for c in range(COLS-1): g.board.g[ROWS-1][c]=1
g.piece=Piece("I"); g.piece.rot=1; g.piece.c=7; g.piece.r=ROWS-4
g.piece.cells(); g.hard_drop()
assert g.state=="done", g.state
# 8. garbage
g=Game(mode="survival",seed=5); g.update(10000); print("garb rows:", sum(1 for r in g.board.g if any(r)))
# 9. overdrive
g=Game(seed=6); g.meter=100; assert g.overdrive(); g.update(5000); assert g.od_active; g.update(6000); assert not g.od_active
print("ALL OK")
