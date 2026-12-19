import os, time, subprocess as sp, json, re, shutil, pathlib, sys
from pathlib import Path
from datetime import datetime
import pymysql
here=Path.cwd()
if Path(os.environ['MYSQL_UNIX_PORT']).resolve()!=here/'m.sock' or not (here/'instance').is_dir():
    raise RuntimeError('Gunakan instans praktikum khusus di direktori ini.')
if (here/'pulih').exists():
    raise RuntimeError('Gunakan folder pemulihan baru.')
socket=str(here/'r.sock')
base=Path(shutil.which('mysqld')).resolve().parent.parent
def connect(sock):
    return pymysql.connect(unix_socket=sock,user='root',autocommit=True)
db=connect(os.environ['MYSQL_UNIX_PORT'])
c=db.cursor()
c.execute('USE db_ecommerce')
def state(cur):
    results={}
    for name in ['pesanan','detail_pesanan','produk','pelanggan']:
        cur.execute('SELECT COUNT(*) FROM '+name)
        number=cur.fetchone()[0]
        cur.execute('CHECKSUM TABLE '+name)
        results[name]=[number,cur.fetchone()[1]]
    return results
def position():
    c.execute('SHOW BINARY LOG STATUS')
    return c.fetchone()[:2]
def run(cmd,**kwargs):
    sp.run(cmd,check=True,**kwargs)
instance=here/'pulih'
options=['mysqld','--no-defaults','--basedir='+str(base),'--datadir='+str(instance)]
if not instance.exists():
    run(options+['--initialize-insecure'])
run(options+['--daemonize','--socket='+socket,'--skip-networking','--mysqlx=OFF','--pid-file='+str(here/'restore.pid'),'--log-error='+str(here/'restore.log'),'--innodb-buffer-pool-size=256M'])
start=time.monotonic()
c.execute('FLUSH BINARY LOGS')
run(['sh','backup.sh'])
elapsed=time.monotonic()-start
dump=sorted(Path('salinan/utama').glob('full*.sql'))[-1]
print('full',dump,dump.stat().st_size,elapsed,flush=True)
log,begin=position()
with dump.open() as file:
    header=file.read(8192)
assert f"SOURCE_LOG_FILE='{log}', SOURCE_LOG_POS={begin}" in header
c.execute("INSERT INTO pelanggan(nama_lengkap,email,kota,tanggal_daftar) VALUES ('Penanda PITR','pitr@demo.test','Surabaya',CURDATE())")
marker=c.lastrowid
before=state(c)
_,end=position()
c.execute('SELECT NOW(6)')
moment=str(c.fetchone()[0])
c.execute("DELETE FROM pelanggan WHERE pelanggan_id=%s AND email='pitr@demo.test'",(marker,))
assert c.rowcount==1
print('marker',marker,'deleted',moment,log,begin,end,flush=True)
c.execute("SELECT COUNT(*) FROM pelanggan WHERE pelanggan_id=%s",(marker,))
assert c.fetchone()[0]==0
c.execute('FLUSH BINARY LOGS')
archive=Path('salinan/binlog')/log
shutil.copy2(here/'instance'/log,archive)
mysql=['mysql','--no-defaults','-S',socket,'-uroot']
start=time.monotonic()
with dump.open('rb') as f:run(mysql,stdin=f)
restore=time.monotonic()-start
with open('replay.sql','wb') as f:run(['mysqlbinlog','--no-defaults',f'--start-position={begin}',f'--stop-position={end}',str(archive)],stdout=f)
with open('replay.sql','rb') as f:run(mysql,stdin=f)
target=connect(socket)
cur=target.cursor()
cur.execute('USE db_ecommerce')
after=state(cur)
cur.execute("SELECT COUNT(*) FROM pelanggan WHERE pelanggan_id=%s",(marker,))
assert cur.fetchone()[0]==1 and before==after
time_total=time.monotonic()-start
report=dict(backup=elapsed,bytes=dump.stat().st_size,position=[log,begin,end],time=moment,marker=marker,before=before,after=after,restore=restore,total=time_total)
print(report)
Path('recovery.json').write_text(json.dumps(report))
run(['mysqladmin','--no-defaults','-uroot','-S',socket,'shutdown'])
