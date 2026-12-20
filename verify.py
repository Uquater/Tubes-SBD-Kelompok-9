import json, os, pymysql, urllib.request, urllib.error, urllib.parse, http.cookiejar
from cryptography.fernet import Fernet
from koneksi import connect as connect_mysql, local_config_path
cfg=json.loads(local_config_path().read_text(encoding='utf-8'))
def connect(user):
    return connect_mysql(user=user,password=cfg.get(user,''),database='db_ecommerce',autocommit=False,lab_only=user=='root')
root=connect('root')
checks=[
 ('operator','manajer','SELECT * FROM v_pelanggan LIMIT 1'),
 ('operator','manajer','SELECT * FROM produk LIMIT 1'),
 ('operator','manajer','UPDATE produk SET stok=stok WHERE produk_id=12'),
 ('operator','manajer','SELECT * FROM pesanan LIMIT 1'),
 ('operator','manajer','SELECT * FROM detail_pesanan LIMIT 1'),
 ('manajer','operator','SELECT * FROM v_bulanan LIMIT 0'),
 ('admin','operator','SELECT * FROM audit_log LIMIT 1'),
 ('admin','operator',"GRANT SELECT ON db_ecommerce.v_bulanan TO 'baca'@'localhost'"),
 ('admin','operator',"INSERT INTO produk(nama_produk,harga,stok) VALUES('Uji',100,1)"),
 ('admin','manajer','SELECT * FROM produk LIMIT 1')]
c=root.cursor()
c.execute("CREATE USER IF NOT EXISTS 'baca'@'localhost' ACCOUNT LOCK")
def attempt(user,query,allow):
    con=connect(user)
    try:
        con.cursor().execute(query)
        assert allow
        return 'OK'
    except pymysql.MySQLError as ex:
        assert not allow and ex.args[0] in (1142,1143,1044),ex
        return str(ex.args[0])
    finally:
        con.rollback()
        con.close()
for i,(user,other,q) in enumerate(checks,1):
    print(i,user,attempt(user,q,True),other,attempt(other,q,False),flush=True)
c.execute("REVOKE UPDATE (stok) ON db_ecommerce.produk FROM 'r_operator'")
try:
    c.execute("FLUSH PRIVILEGES")
    print('UPDATE stok setelah REVOKE:',attempt('operator',checks[2][2],False))
finally:
    c.execute("GRANT UPDATE (stok) ON db_ecommerce.produk TO 'r_operator'")
    c.execute("FLUSH PRIVILEGES")
print('UPDATE stok setelah GRANT ulang:',attempt('operator',checks[2][2],True))
print('UPDATE harga operator:',attempt('operator','UPDATE produk SET harga=harga WHERE produk_id=12',False))
c.execute("SELECT pelaku,sebelum,sesudah FROM audit_log WHERE pelaku='uji' LIMIT 1")
print('Audit:',c.fetchone())
c.execute('SELECT kontak_enc FROM pelanggan WHERE pelanggan_id=1')
fernet = Fernet(os.environ.get('NIAGA_FERNET_KEY') or cfg['key'])
assert fernet.decrypt(c.fetchone()[0]) == b'kontak-fiktif-001'
print('Dekripsi kontak uji OK')
url='http://127.0.0.1:18409'
opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def send(path,fields,method='POST'):
    req=urllib.request.Request(url+path,data=urllib.parse.urlencode(fields).encode(),method=method)
    with opener.open(req) as response:return json.load(response)
for username in ['admin','uji','operator','manajer']:
    assert send('/login',{'user':username,'pass':cfg[username]})['role']==username
    print('Login',username,'OK')
try:send('/login',{'user':"O'Brian",'pass':'fiktif'})
except urllib.error.HTTPError as e:
    print('Nama berapostrof tanpa akun:',e.code)
    assert e.code==401
else:raise AssertionError()
send('/login',{'user':'admin','pass':cfg['admin']})
for entity,data in [('pelanggan',dict(nama_lengkap='Tes',email='uji99@example.test',kota='Solo')),('produk',dict(nama_produk='Uji',kategori='Uji',harga='5000',stok='5'))]:
    path='/api/'+entity
    key=entity+'_id'
    pk=send(path,data)['id']
    assert any(row[key]==pk for row in json.load(opener.open(url+path))['data'])
    data[key]=pk
    data[next(iter(data))]='Revisi'
    assert send(path,data,'PUT')['affected']==1
    assert send(path,{key:pk},'DELETE')['affected']==1
    print('CRUD',entity,'OK')
