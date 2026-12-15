"""Disposable local PostgreSQL verification; never connects to existing databases."""
import os, socket, subprocess, sys, tempfile
from pathlib import Path
from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parents[2]
PG = Path(os.environ.get('PG_BIN', r'C:\Program Files\PostgreSQL\19\bin'))
MODULES = [ROOT/'backend/modules'/name for name in ('acces-entreprises-supervision','traitement-factures','validation-ventes-achats-paiements')]
TMP = Path(tempfile.mkdtemp(prefix='mizane-three-modules-'))
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0)); PORT=sock.getsockname()[1]
DB='mizane_verify_empty'
URL=f'postgresql+psycopg://test_admin@127.0.0.1:{PORT}/{DB}'

def run(args, **kwargs):
    r=subprocess.run(args, text=True, capture_output=True, timeout=120, **kwargs)
    if r.returncode: raise RuntimeError(f'{args[0]} failed: {r.stderr[-1500:]}')
    return r.stdout

run([str(PG/'initdb.exe'),'-D',str(TMP/'data'),'-A','trust','-U','test_admin','--no-locale','--encoding=UTF8'])
started=False
try:
    with (TMP/'pg.log').open('w') as log:
        r=subprocess.run([str(PG/'pg_ctl.exe'),'-D',str(TMP/'data'),'-l',str(TMP/'server.log'),'-o',f'-h 127.0.0.1 -p {PORT}','-w','start'],stdout=log,stderr=log,timeout=60)
    if r.returncode: raise RuntimeError((TMP/'pg.log').read_text(errors='replace'))
    started=True
    run([str(PG/'createdb.exe'),'-h','127.0.0.1','-p',str(PORT),'-U','test_admin',DB])
    engine=create_engine(URL)
    previous={}
    versions={}
    for i,module in enumerate(MODULES,1):
        env=os.environ.copy(); env['DATABASE_URL']=URL; env['STORAGE_PATH']=str(TMP/'uploads')
        run([sys.executable,'-m','alembic','-c','alembic.ini','upgrade','head'],cwd=module,env=env)
        tables=set(inspect(engine).get_table_names(schema='public'))
        assert previous.keys() <= tables, f'M{i} removed another module table: {previous.keys()-tables}'
        for table, columns in previous.items():
            assert tuple(c['name'] for c in inspect(engine).get_columns(table)) == columns, f'M{i} changed {table}'
        added=tables-previous.keys()
        assert all(x.startswith(f'm{i}_') for x in added), f'unexpected tables: {added}'
        with engine.connect() as c:
            version=c.execute(text(f'SELECT version_num FROM m{i}_alembic_version')).scalar_one()
            for old, old_version in versions.items():
                assert c.execute(text(f'SELECT version_num FROM m{old}_alembic_version')).scalar_one() == old_version
        versions[i]=version
        print(f'M{i}: added={sorted(added)} version={version}',flush=True)
        previous={table: tuple(c['name'] for c in inspect(engine).get_columns(table)) for table in tables}
    with engine.connect() as c:
        print('database=',c.execute(text('SELECT current_database()')).scalar_one(),'schema=',c.execute(text('SELECT current_schema()')).scalar_one(),flush=True)
    print('ALL TABLES:',', '.join(sorted(previous)),flush=True)
    for module in MODULES:
        env=os.environ.copy(); env['DATABASE_URL']=URL
        run([sys.executable,'-m','alembic','-c','alembic.ini','upgrade','head'],cwd=module,env=env)
    assert set(inspect(engine).get_table_names(schema='public')) == previous.keys(), 'repeat migration changed table list'
    print('All three histories re-applied without changes',flush=True)
    # API test in a separate process so the three packages named app cannot collide.
    probe=run([sys.executable,str(ROOT/'tests/integration/upload_probe.py')],cwd=ROOT,env={**os.environ,'DATABASE_URL':URL,'STORAGE_PATH':str(TMP/'uploads')})
    print('UPLOAD PROBE:',probe.strip(),flush=True)
    supervision=run([sys.executable,str(ROOT/'tests/integration/module1_supervision_probe.py')],cwd=ROOT,env={**os.environ,'DATABASE_URL':URL})
    print('SUPERVISION PROBE:',supervision.strip(),flush=True)
finally:
    if started:
        with (TMP/'pg_stop.log').open('w') as log:
            subprocess.run([str(PG/'pg_ctl.exe'),'-D',str(TMP/'data'),'-m','fast','-w','stop'],stdout=log,stderr=log,timeout=60)
    print('Temporary cluster stopped; files:',TMP,flush=True)
