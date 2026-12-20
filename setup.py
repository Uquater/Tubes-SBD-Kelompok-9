import os, secrets, bcrypt, json
from cryptography.fernet import Fernet
from koneksi import connect, local_config_path

db=connect(user='root',database='db_ecommerce',autocommit=True,lab_only=True)
c=db.cursor()
cfg={user:secrets.token_urlsafe(20) for user in ['admin','operator','manajer','uji','layanan','secret']}
cfg['key']=os.environ.get('NIAGA_FERNET_KEY') or Fernet.generate_key().decode()
fernet=Fernet(cfg['key'])
config_path = local_config_path()
with config_path.open('x', encoding='utf-8') as file:
    if os.name != 'nt':
        config_path.chmod(0o600)
    json.dump(cfg,file)
for role in ('admin','operator','manajer'):
    c.execute(f"CREATE USER '{role}'@'localhost' IDENTIFIED BY %s",(cfg[role],))
    c.execute(f"GRANT 'r_{role}' TO '{role}'@'localhost'")
    c.execute(f"SET DEFAULT ROLE ALL TO '{role}'@'localhost'")
for role in ('admin','operator','manajer','uji'):
    hashed=bcrypt.hashpw(cfg[role].encode(),bcrypt.gensalt(10))
    c.execute('INSERT INTO pengguna VALUES (%s,%s,%s)',(role,hashed,role))
c.execute("CREATE USER 'layanan'@'localhost' IDENTIFIED BY %s",(cfg['layanan'],))
for table,rights in [('pengguna','SELECT'),('pelanggan','SELECT,INSERT,UPDATE,DELETE'),('produk','SELECT,INSERT,UPDATE,DELETE'),('pesanan','SELECT,INSERT'),('detail_pesanan','SELECT,INSERT')]:
    c.execute(f"GRANT {rights} ON db_ecommerce.{table} TO 'layanan'@'localhost'")
token=fernet.encrypt(b'kontak-fiktif-001')
c.execute('UPDATE pelanggan SET kontak_enc=%s WHERE pelanggan_id=1',(token,))
c.execute('SELECT kontak_enc FROM pelanggan WHERE pelanggan_id=1')
print('Dekripsi cocok:',fernet.decrypt(c.fetchone()[0])==b'kontak-fiktif-001')
