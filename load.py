import os,time,json,pymysql
db=pymysql.connect(unix_socket=os.environ['MYSQL_UNIX_PORT'],user='root',database='db_ecommerce',local_infile=True,autocommit=True)
c=db.cursor()
def query(sql):
    c.execute(sql)
    print(sql,flush=True)
    for row in c.fetchall():print(*row,flush=True)
times={}
for name in ['pelanggan','produk','pesanan','detail_pesanan']:
    cols=' (pelanggan_id,nama_lengkap,email,kota,tanggal_daftar)' if name=='pelanggan' else ''
    start=time.monotonic()
    query(f"LOAD DATA LOCAL INFILE 'data/{name}.csv' INTO TABLE {name} FIELDS TERMINATED BY ','"+cols)
    times[name]=time.monotonic()-start
    query("SHOW WARNINGS LIMIT 3")
    query(f'SELECT COUNT(*) FROM {name}')
    query(f'ANALYZE TABLE {name}')
json.dump(times,open('import.json','w'))
query("SELECT TABLE_NAME,DATA_LENGTH,INDEX_LENGTH FROM information_schema.TABLES WHERE TABLE_SCHEMA='db_ecommerce'")
query('SELECT status_pesanan, COUNT(*) FROM pesanan GROUP BY status_pesanan')
query('SELECT COUNT(*) FROM pesanan p LEFT JOIN pelanggan c USING(pelanggan_id) WHERE c.pelanggan_id IS NULL')
query('SELECT COUNT(*) FROM detail_pesanan d LEFT JOIN produk pr USING(produk_id) LEFT JOIN pesanan p USING(pesanan_id) WHERE p.pesanan_id IS NULL OR pr.produk_id IS NULL')
query('SELECT COUNT(*) FROM pesanan p LEFT JOIN (SELECT pesanan_id,SUM(subtotal) AS nilai FROM detail_pesanan GROUP BY pesanan_id) s USING(pesanan_id) WHERE nilai IS NULL OR nilai<>total_harga')
