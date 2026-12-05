#!/usr/bin/env python3
"""Independent 8x8 move oracle for Faerie-Lab-Bent-0.3. Standard pieces + Fox/Gryphon.
Run: python test_bent.py path/to/stockfish[.exe]
The oracle tests exact paths, legal king safety, castling, en passant and promotion.
"""
from __future__ import annotations
from pathlib import Path
import sys, subprocess, threading, queue, tempfile, random, re
from dataclasses import dataclass

FILES='abcdefgh'
SQ=[(x,y) for y in range(8) for x in range(8)]
PROMOS='qrbnfg'
VARIANT='''[faerie-bent-test:chess]
customPiece1 = f:W-F
customPiece2 = g:F-R
startFen = rngqkbnf/pppppppp/8/8/8/8/PPPPPPPP/FNBGKBNR w KQkq - 0 1
castling = true
castlingRookPieces = rfg
promotionPieceTypesWhite = qrbnfg
promotionPieceTypesBlack = qrbnfg
pieceToCharTable = -
'''
def sq(s):return (FILES.index(s[0]),int(s[1])-1)
def name(s):return FILES[s[0]]+str(s[1]+1)
def sign(x):return (x>0)-(x<0)
def white(p):return p.isupper()
@dataclass
class Pos:
    board:dict
    side:bool=True
    rights:str='-'
    ep:tuple|None=None
    def fen(self):
        rows=[]
        for y in reversed(range(8)):
            row=''.join(self.board.get((x,y),'1') for x in range(8))
            rows.append(re.sub(r'1+',lambda m:str(len(m[0])),row))
        return '/'.join(rows)+(' w ' if self.side else ' b ')+(self.rights or '-')+' '+(name(self.ep) if self.ep else '-')+' 0 1'

def parse(fen):
    placement,side,rights,ep,*_=fen.split()
    b={}
    for y,row in zip(reversed(range(8)),placement.split('/')):
        x=0
        for p in row:
            if p.isdigit():x+=int(p)
            else:b[x,y]=p;x+=1
    return Pos(b,side=='w',rights if rights!='-' else '',sq(ep) if ep!='-' else None)

def attack(b,a,t):
    if a==t:return False
    p=b[a].lower(); dx=t[0]-a[0];dy=t[1]-a[1];x=abs(dx);y=abs(dy);sx=sign(dx);sy=sign(dy)
    if p=='p':return x==1 and dy==(1 if white(b[a]) else -1)
    if p=='k':return max(x,y)==1
    if p=='n':return sorted((x,y))==[1,2]
    if p=='f':
        if x+y==1:return True
        if (x,y)==(2,1):return (a[0]+sx,a[1]) not in b
        if (x,y)==(1,2):return (a[0],a[1]+sy) not in b
        return False
    if p=='g':
        if min(x,y)!=1:return False
        if x==y:return True
        if x==1:return all((t[0],a[1]+sy*n) not in b for n in range(1,y))
        return all((a[0]+sx*n,t[1]) not in b for n in range(1,x))
    if p=='q' or p=='b' or p=='r':
        if not ((p in 'bq' and x==y) or (p in 'rq' and (x==0 or y==0))):return False
        return all((a[0]+sx*n,a[1]+sy*n) not in b for n in range(1,max(x,y)))
    raise ValueError(p)

def king(b,s):return next(a for a,p in b.items() if p==('K' if s else 'k'))
def check(b,s):return {a for a,p in b.items() if white(p)!=s and attack(b,a,king(b,s))}
def apply(pos,m):
    a,t=sq(m[:2]),sq(m[2:4]); b=pos.board.copy(); p=b.pop(a); s=pos.side; captured=b.pop(t,None); rights=pos.rights; ep=None
    if p.lower()=='p':
        if pos.ep==t and captured is None and a[0]!=t[0]:b.pop((t[0],a[1]))
        if abs(a[1]-t[1])==2:ep=(a[0],(a[1]+t[1])//2)
        if len(m)==5:p=m[4].upper() if s else m[4]
    if p.lower()=='k':
        if abs(a[0]-t[0])==2:
            c=(7 if t[0]>a[0] else 0,a[1]);r=(5 if t[0]>a[0] else 3,a[1]);b[r]=b.pop(c)
        rights=''.join(c for c in rights if c.isupper()!=s)
    for loc,c in [((0,0),'Q'),((7,0),'K'),((0,7),'q'),((7,7),'k')]:
        if loc==a or loc==t:rights=rights.replace(c,'')
    b[t]=p
    return Pos(b,not s,rights,ep)

def moves(pos):
    b=pos.board;s=pos.side;out=[]
    for a,p in b.items():
        if white(p)!=s:continue
        for t in SQ:
            if t==a or t in b and (white(b[t])==s or b[t].lower()=='k'):continue
            if p.lower()=='p':
                dy=1 if s else -1
                ok=(t[0]==a[0] and t not in b and (t[1]==a[1]+dy or (a[1]==(1 if s else 6) and t[1]==a[1]+2*dy and (a[0],a[1]+dy) not in b))) or (attack(b,a,t) and (t in b or pos.ep==t))
                if not ok:continue
                suffixes=PROMOS if t[1] in (0,7) else ['']
            else:
                if not attack(b,a,t):continue
                suffixes=['']
            for suf in suffixes:
                m=name(a)+name(t)+suf
                if not check(apply(pos,m).board,s):out.append(m)
        if p.lower()=='k' and a==(4,0 if s else 7) and not check(b,s):
            y=a[1]
            for c,d,transit,corner,clear in [('K',6,5,7,[5,6]),('Q',2,3,0,[1,2,3])]:
                if (c if s else c.lower()) not in pos.rights:continue
                if (corner,y) not in b or white(b[corner,y])!=s:continue
                if any((x,y) in b for x in clear):continue
                bt=b.copy();bt.pop(a);bt[transit,y]=p
                if check(bt,s):continue
                m=name(a)+name((d,y))
                if not check(apply(pos,m).board,s):out.append(m)
    return set(out)

class UCI:
    def __init__(self,path):
        self.p=subprocess.Popen([str(path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        self.q=queue.Queue()
        def read():
            for l in self.p.stdout:self.q.put(l.strip())
            self.q.put(None)
        threading.Thread(target=read,daemon=True).start()
    def send(self,s):self.p.stdin.write(s+'\n');self.p.stdin.flush()
    def until(self,pred,timeout=30):
        out=[]
        while True:
            try:l=self.q.get(timeout=timeout)
            except queue.Empty:raise RuntimeError('timeout: '+'\n'.join(out[-12:]))
            if l is None:raise RuntimeError('engine exited: '+'\n'.join(out[-12:]))
            out.append(l)
            if pred(l):return out
    def ready(self):self.send('isready');return self.until(lambda l:l=='readyok')
    def perft(self,pos,depth=1):
        self.send('position fen '+pos.fen());self.send('d');out=self.ready()
        actual=next(l for l in out if l.startswith('Checkers:')).split(':',1)[1].split()
        expected={name(a) for a in check(pos.board,pos.side)}
        assert set(actual)==expected,('checkers',pos.fen(),actual,expected,out)
        self.send(f'go perft {depth}');out=self.until(lambda l:'Nodes searched:' in l)
        return {m[1]:int(m[2]) for l in out if (m:=re.match(r'^([a-h][1-8][a-h][1-8][a-z]?):\s*(\d+)$',l))}
    def close(self):
        if self.p.poll() is None:self.send('quit');self.p.wait(timeout=10)

def main():
    path=Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        ini=Path(tmp)/'variants.ini';ini.write_text(VARIANT)
        u=UCI(path)
        try:
            u.send('uci');hello=u.until(lambda l:l=='uciok');assert any('Faerie-Lab-Bent-0.3' in l for l in hello)
            u.send('setoption name Use NNUE value false');u.send('setoption name Threads value 1');u.send('setoption name Hash value 16');u.send('setoption name VariantPath value '+str(ini));u.ready();u.send('setoption name UCI_Variant value faerie-bent-test');u.ready()
            # Central movement, occupied intermediate and destination squares, bent
            # checks and evasions, pin, castling, en passant and promotion.
            cases=[
              '7k/8/8/8/3F4/8/8/K7 w - - 0 1',
              '7k/8/8/3P4/2pF4/8/8/K7 w - - 0 1',
              '7k/8/8/8/3G4/8/8/K7 w - - 0 1',
              '7k/8/4p3/2P1p3/3G4/8/8/K7 w - - 0 1',
              '7k/8/1K6/R7/8/8/8/g7 w - - 0 1',
              '7k/8/8/4K3/8/8/1P6/g7 w - - 0 1',
              '7k/8/8/8/8/8/1P2K3/g7 w - - 0 1',
              '7k/8/8/8/8/8/4K3/g7 w - - 0 1',
              '7k/8/8/3K4/8/8/3N4/2g5 w - - 0 1',
              '7k/8/8/5K2/3fR3/8/8/8 w - - 0 1',
              '7k/8/8/5K2/3f4/8/4R3/8 w - - 0 1',
              '4k3/8/8/8/8/8/8/F3K2G w KQ - 0 1',
              '4k3/8/8/8/8/4g3/8/F3K2G w KQ - 0 1',
              '4k3/P7/8/8/8/8/8/4K3 w - - 0 1',
              '3k4/8/8/3pP3/8/8/8/4K3 w - d6 0 1',
              '7k/5KG1/6P1/8/8/8/8/8 b - - 0 1', # Gryphon mate
              '6Fk/5K2/6P1/8/8/8/8/8 b - - 0 1', # Fox mate
              'k7/8/8/4Pp1K/3g4/8/8/8 w - f6 0 1', # EP exposes own king
              '8/8/8/4Pp1k/3G4/8/8/K7 w - f6 0 1', # EP gives bent discovered check
              '8/3P1k2/8/8/8/8/8/K7 w - - 0 1', # Bent promotion gives check
              '8/8/8/8/4k3/8/8/F3K2G w KQ - 0 1', # Castling gives bent check
              'rngqkbnf/pppppppp/8/8/8/8/PPPPPPPP/FNBGKBNR w KQkq - 0 1',
            ]
            checked=0;deep=0
            def verify(pos,depth=1):
                nonlocal checked,deep
                expected=moves(pos);actual=u.perft(pos,depth)
                assert set(actual)==expected,('legal mismatch',pos.fen(),'missing',sorted(expected-set(actual)),'extra',sorted(set(actual)-expected))
                checked+=1
                if depth==2:
                    ref={m:len(moves(apply(pos,m))) for m in expected}
                    assert actual==ref,('perft2 mismatch',pos.fen(),{m:(ref[m],actual[m]) for m in ref if ref[m]!=actual[m]})
                    deep+=1
            for fen in cases:
                pos=parse(fen)
                if check(pos.board,not pos.side):
                    print('Skipped illegal test position:',fen);continue
                verify(pos,2)
            rng=random.Random(20261201)
            for game in range(4):
                pos=parse(VARIANT.split('startFen = ')[1].split('\n')[0]);
                for ply in range(50):
                    verify(pos,2 if ply%20==0 else 1)
                    ms=sorted(moves(pos))
                    if not ms:break
                    pos=apply(pos,rng.choice(ms))
            # Engine search exercises gives_check, SEE and make/unmake, not merely perft.
            searched=0
            for fen in [cases[0],cases[2],cases[4],cases[8],cases[11],cases[-1]]:
                pos=parse(fen)
                if check(pos.board,not pos.side):continue
                u.send('position fen '+pos.fen());u.send('go depth 5');out=u.until(lambda l:l.startswith('bestmove '));best=out[-1].split()[1]
                assert best in moves(pos),('search illegal bestmove',fen,best,out)
                searched+=1
            # No changes to ordinary chess move generation.
            u.send('setoption name UCI_Variant value chess');u.ready();u.send('position startpos');u.send('go perft 3');out=u.until(lambda l:'Nodes searched:' in l);assert out[-1].endswith('8902'),out[-1]
            print(f'PASS: {checked} positions matched the independent legal-move/check oracle, including {deep} depth-2 perft comparisons; {searched} depth-5 searches; standard chess perft(3)=8902.')
        finally:u.close()
if __name__=='__main__':main()
