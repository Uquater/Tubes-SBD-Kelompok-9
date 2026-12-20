import json, bcrypt, pymysql
from contextlib import closing
from flask import Flask, request, session, abort, jsonify, send_from_directory
from waitress import serve
from koneksi import connect as connect_mysql, local_config_path

cfg=json.loads(local_config_path().read_text(encoding='utf-8'))
app=Flask(__name__)
app.secret_key=cfg['secret']
app.config['SESSION_COOKIE_SAMESITE']='Strict'
def connect():
    return connect_mysql(user='layanan',password=cfg['layanan'],database='db_ecommerce',cursorclass=pymysql.cursors.DictCursor)
@app.get('/')
def index():
    return send_from_directory(app.root_path,'index.html')
@app.post('/login')
def login():
    with closing(connect()) as db:
        c=db.cursor()
        c.execute('SELECT * FROM pengguna WHERE username=%s',(request.form['user'],))
        user=c.fetchone()
        if not user or not bcrypt.checkpw(request.form['pass'].encode(),user['sandi']):
            abort(401)
        session['role']=user['peran']
        return jsonify(role=session['role'])
@app.route('/api/<entity>', methods=['GET','POST','PUT','DELETE'])
def api(entity):
    role=session.get('role')
    if not role: abort(401)
    data=request.values
    method=request.method
    with closing(connect()) as db:
        c=db.cursor()
        c.execute('SET @pelaku=%s',(role,))
        if entity=='pesanan' and method=='GET':
            page=max(1,int(data.get('page',1)))
            c.execute('''SELECT pesanan_id,pelanggan_id,tanggal_pesanan,total_harga,status_pesanan
            FROM pesanan WHERE status_pesanan=%s AND tanggal_pesanan>=%s AND tanggal_pesanan<%s
            ORDER BY tanggal_pesanan DESC,pesanan_id DESC LIMIT 20 OFFSET %s''',
            (data.get('status','PAID'),data.get('awal','2024-01-01'),data.get('akhir','2030-01-01'),(page-1)*20))
        elif entity=='detail' and method=='GET':
            c.execute('SELECT nama_produk,jumlah,subtotal FROM detail_pesanan JOIN produk USING(produk_id) WHERE pesanan_id=%s',(data['id'],))
        elif entity=='laporan' and method=='GET' and role in ('admin','manajer','uji'):
            c.execute("""SELECT DATE_FORMAT(tanggal_pesanan,'%%Y-%%m') bulan,COUNT(*) transaksi,SUM(total_harga) omzet
            FROM pesanan WHERE status_pesanan IN ('PAID','SHIPPED') AND tanggal_pesanan>=%s AND tanggal_pesanan<%s GROUP BY bulan ORDER BY bulan""",(data.get('awal','2024-01-01'),data.get('akhir','2026-01-01')))
        elif entity=='checkout' and method=='POST' and role in ('admin','operator','uji'):
            qty=int(data['jumlah'])
            if not 1<=qty<=10: abort(400)
            pid=int(data['produk_id'])
            c.execute('SELECT harga,stok FROM produk WHERE produk_id=%s FOR UPDATE',(pid,))
            product=c.fetchone()
            if not product or product['stok']<qty: abort(409)
            total=qty*product['harga']
            c.execute("INSERT INTO pesanan(pelanggan_id,tanggal_pesanan,total_harga,status_pesanan) VALUES(%s,NOW(),%s,'PENDING')",(data['pelanggan_id'],total))
            oid=c.lastrowid
            c.execute('INSERT INTO detail_pesanan(pesanan_id,produk_id,jumlah,subtotal) VALUES(%s,%s,%s,%s)',(oid,pid,qty,total))
            c.execute('UPDATE produk SET stok=stok-%s WHERE produk_id=%s',(qty,pid))
            db.commit()
            return jsonify(pesanan_id=oid),201
        elif entity in ('produk','pelanggan') and role=='admin':
            cols=['nama_produk','kategori','harga','stok'] if entity=='produk' else ['nama_lengkap','email','kota']
            key=entity+'_id'
            if method=='GET':
                c.execute(f"SELECT {key},{','.join(cols)} FROM {entity} ORDER BY {key} DESC LIMIT 20")
            else:
                if method=='DELETE':
                    c.execute(f'DELETE FROM {entity} WHERE {key}=%s',(data[key],))
                else:
                    values=[data[col] for col in cols]
                    if method=='POST':
                        c.execute(f"INSERT INTO {entity}({','.join(cols)}) VALUES ({','.join(['%s']*len(cols))})",values)
                    else:
                        assignments=','.join(col+'=%s' for col in cols)
                        c.execute(f"UPDATE {entity} SET {assignments} WHERE {key}=%s",values+[data[key]])
                db.commit()
                return jsonify(id=c.lastrowid,affected=c.rowcount)
        else: abort(403)
        return jsonify(data=c.fetchall())
if __name__=='__main__':
    serve(app,host='127.0.0.1',port=18409,threads=8)
