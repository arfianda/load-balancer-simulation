CREATE TABLE IF NOT EXISTS produk (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nama_produk VARCHAR(100),
    stok INT,
    version INT DEFAULT 1
);

INSERT INTO produk (nama_produk, stok, version) VALUES ('Laptop Asus', 10, 1);