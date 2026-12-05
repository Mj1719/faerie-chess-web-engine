"""Run the exact WASM C++ bridge with a Linux native harness against saved fixtures."""
import json,pathlib,subprocess,sys,tempfile,re
base=pathlib.Path(__file__).resolve().parents[1]
fixtures=json.loads((base/'tests/fixtures.json').read_text())
exe=pathlib.Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/'native-test/faerie-web-native'
with tempfile.TemporaryDirectory() as tmp:
    paths={}; commands=[]
    for f in fixtures:
        ini=f['ini']
        if ini and ini not in paths:
            p=pathlib.Path(tmp)/f'variant-{len(paths)}.ini';p.write_text(ini);paths[ini]=str(p)
        commands.extend([paths.get(ini,''),f.get('fen',''),' '.join(f.get('moves',[])),f['mode'],str(f['limit'])])
    # Test a bad move then a valid request: no stale or corrupted position.
    commands.extend(['','','a1a8','position','0','','','','perft','3'])
    out=subprocess.run([str(exe)],input='\n'.join(commands)+'\n',text=True,capture_output=True,timeout=120,check=True)
    results=re.findall(r'@@BEGIN@@\n(.*?)\n@@END@@',out.stdout,re.S)
    assert len(results)==len(fixtures)+2,(len(results),out.stderr[-1000:])
    search_differences=[]
    for i,(f,raw) in enumerate(zip(fixtures,results)):
        assert not raw.startswith('ERROR:'),(i,f['name'],raw)
        perft={m[1]:int(m[2]) for m in re.finditer(r'^([a-h][1-8][a-h][1-8][a-z]?):\s*(\d+)$',raw,re.M)}
        assert perft==f['perft'],(i,f['name'],f['fen'],perft,f['perft'])
        assert int(re.search(r'Nodes searched: (\d+)',raw)[1])==sum(perft.values())
        assert sorted(re.search(r'^Checkers:([^\n]*)',raw,re.M)[1].split())==f['checkers'],(i,'checkers')
        if 'currentFen' in f:assert re.search(r'^Fen: (.*)$',raw,re.M)[1].strip()==f['currentFen'],(i,'fen')
        if 'best' in f:
            best=re.search(r'^bestmove (\S+)',raw,re.M)[1];assert best in perft,(i,'illegal best move',best)
            infos=[l for l in raw.splitlines() if ' score ' in l and ' pv ' in l and 'lowerbound' not in l and 'upperbound' not in l]
            m=re.search(r'score (cp|mate) (-?\d+)',infos[-1]);score={'kind':m[1],'value':int(m[2])*(1 if re.search(r'^Fen: (.*)$',raw,re.M)[1].split()[1]=='w' else -1)}
            if best!=f['best'] or score!=f.get('score'):search_differences.append((i,f['name'],f['best'],best,f.get('score'),score))
    assert results[-2].startswith('ERROR: Illegal move'),results[-2]
    assert 'Nodes searched: 8902' in results[-1]
    print(f'PASS: {len(fixtures)} fixtures: all legal moves, perft, checkers and reference FENs matched; invalid move recovery passed.')
    print('Fixed-depth search differences vs original native engine:',search_differences)
    assert not search_differences, 'Investigate before publishing browser build'
