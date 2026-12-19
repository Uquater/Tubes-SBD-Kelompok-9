USE db_ecommerce;
CREATE TABLE pengguna (
  username VARCHAR(40) PRIMARY KEY, sandi BINARY(60) NOT NULL,
  peran ENUM('admin','operator','manajer','uji') NOT NULL
);
CREATE TABLE audit_log (
  id BIGINT AUTO_INCREMENT PRIMARY KEY, produk_id INT,
  sebelum INT, sesudah INT, pelaku VARCHAR(100), waktu DATETIME
);
CREATE TRIGGER audit_stok AFTER UPDATE ON produk FOR EACH ROW
INSERT INTO audit_log (produk_id,sebelum,sesudah,pelaku,waktu)
VALUES (NEW.produk_id,OLD.stok,NEW.stok,COALESCE(@pelaku,USER()),NOW());
CREATE VIEW v_pelanggan AS
SELECT pelanggan_id,nama_lengkap,kota FROM pelanggan;
CREATE VIEW v_bulanan AS
SELECT DATE_FORMAT(tanggal_pesanan,'%Y-%m') bulan,
       SUM(total_harga) omzet FROM pesanan
WHERE status_pesanan IN ('PAID','SHIPPED') GROUP BY bulan;
CREATE ROLE 'r_admin','r_operator','r_manajer';
GRANT SELECT ON db_ecommerce.v_pelanggan TO 'r_operator';
GRANT SELECT ON db_ecommerce.produk TO 'r_operator';
GRANT UPDATE (stok) ON db_ecommerce.produk TO 'r_operator';
GRANT SELECT ON db_ecommerce.pesanan TO 'r_operator';
GRANT SELECT ON db_ecommerce.detail_pesanan TO 'r_operator';
GRANT SELECT ON db_ecommerce.v_bulanan TO 'r_manajer';
GRANT SELECT ON db_ecommerce.audit_log TO 'r_admin';
GRANT SELECT ON db_ecommerce.v_bulanan TO 'r_admin' WITH GRANT OPTION;
GRANT INSERT ON db_ecommerce.produk TO 'r_admin';
GRANT SELECT ON db_ecommerce.produk TO 'r_admin';
