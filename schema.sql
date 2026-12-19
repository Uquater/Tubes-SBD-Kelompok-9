CREATE DATABASE db_ecommerce CHARACTER SET utf8mb4;
USE db_ecommerce;
CREATE TABLE pelanggan (
  pelanggan_id INT AUTO_INCREMENT PRIMARY KEY,
  nama_lengkap VARCHAR(100) NOT NULL,
  email VARCHAR(100) UNIQUE NOT NULL,
  kota VARCHAR(50), tanggal_daftar DATE,
  kontak_enc VARBINARY(256)
) ENGINE=InnoDB;
CREATE TABLE produk (
  produk_id INT AUTO_INCREMENT PRIMARY KEY,
  nama_produk VARCHAR(100) NOT NULL,
  kategori VARCHAR(50), harga DECIMAL(12,2) NOT NULL,
  stok INT NOT NULL, CHECK(harga>=0), CHECK(stok>=0)
) ENGINE=InnoDB;
CREATE TABLE pesanan (
  pesanan_id INT AUTO_INCREMENT PRIMARY KEY,
  pelanggan_id INT NOT NULL,
  tanggal_pesanan DATETIME NOT NULL,
  total_harga DECIMAL(12,2) NOT NULL CHECK (total_harga >= 0),
  status_pesanan VARCHAR(20) NOT NULL,
  FOREIGN KEY (pelanggan_id) REFERENCES pelanggan(pelanggan_id),
  INDEX idx_status_tanggal (status_pesanan, tanggal_pesanan)
) ENGINE=InnoDB;
CREATE TABLE detail_pesanan (
  detail_id INT AUTO_INCREMENT PRIMARY KEY,
  pesanan_id INT NOT NULL, produk_id INT NOT NULL,
  jumlah INT NOT NULL CHECK (jumlah>0),
  subtotal DECIMAL(12,2) NOT NULL CHECK (subtotal>=0),
  FOREIGN KEY (pesanan_id) REFERENCES pesanan(pesanan_id),
  FOREIGN KEY (produk_id) REFERENCES produk(produk_id)
) ENGINE=InnoDB;
