from pathlib import Path
from datetime import datetime, timedelta
from random import Random
import csv, time, json

folder=Path('data')
folder.mkdir(exist_ok=True)
rng=Random(902)
durations={}
def write(name,rows):
    start=time.monotonic()
    with (folder/(name+'.csv')).open('w',newline='') as file:
        csv.writer(file,lineterminator='\n').writerows(rows)
    durations[name]=time.monotonic()-start
cities=['Surabaya','Bandung','Jakarta','Semarang','Bogor','Solo','Malang']
goods=['Buku tulis','Pensil','Lampu meja','Kursi','Kabel','Mouse','Keyboard','Tas']
prices=[0]+[rng.randint(5,850)*1000 for _ in range(3000)]
write('pelanggan',((i,f'Pelanggan {i}',f'p{i}@example.test',rng.choice(cities),'2023-01-01') for i in range(1,3001)))
write('produk',((i,f'{goods[i%8]} {i}',['Alat tulis','Perabot','Elektronik','Aksesori'][i%8//2],prices[i],5000) for i in range(1,3001)))
def orders():
    start=datetime(2024,1,1)
    statuses=['PENDING','PAID','SHIPPED','CANCELLED']
    with (folder/'detail_pesanan.csv').open('w',newline='') as f:
        detail=csv.writer(f,lineterminator='\n')
        for i in range(1,1_000_001):
            product=1+int(rng.random()**2*3000)
            qty=rng.choice([1,1,1,2,2,3,4])
            total=prices[product]*qty
            date=start+timedelta(seconds=rng.randrange(731*86400))
            status=rng.choices(statuses,weights=[12,34,48,6])[0]
            detail.writerow((i,i,product,qty,total))
            yield i,rng.randint(1,3000),date,total,status
write('pesanan',orders())
Path('durasi.json').write_text(json.dumps(durations))
