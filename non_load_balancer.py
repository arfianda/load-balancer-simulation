import mysql.connector
import time

# Konfigurasi Koneksi Database
config_master  = {"host": "localhost", "port": 3306, "user": "root", "password": "rootpassword", "database": "replikasi_db"}
config_slave_1 = {"host": "localhost", "port": 3307, "user": "root", "password": "rootpassword", "database": "replikasi_db"}
config_slave_2 = {"host": "localhost", "port": 3308, "user": "root", "password": "rootpassword", "database": "replikasi_db"}

def inisialisasi_tabel_di_semua_db():
    """Memastikan tabel produk ada di Master, Slave 1, dan Slave 2"""
    semua_config = [("Master", config_master), ("Slave 1", config_slave_1), ("Slave 2", config_slave_2)]
    query_buat_tabel = """
    CREATE TABLE IF NOT EXISTS produk (
        id INT PRIMARY KEY,
        nama_produk VARCHAR(100),
        stok INT,
        version INT DEFAULT 1
    );
    """
    for nama, config in semua_config:
        try:
            conn = mysql.connector.connect(**config)
            cursor = conn.cursor()
            cursor.execute(query_buat_tabel)
            conn.commit()
            cursor.close()
            conn.close()
        except:
            pass

def simulasikan_update_dan_replikasi():
    # Reset semua ke Versi 1
    for config in [config_master, config_slave_1, config_slave_2]:
        conn = mysql.connector.connect(**config)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO produk (id, nama_produk, stok, version) VALUES (1, 'Laptop Asus', 10, 1) ON DUPLICATE KEY UPDATE stok=10, version=1")
        conn.commit()
        cursor.close()
        conn.close()

    print("\n--- [PROSES] User mengupdate stok di Master ---")
    # Master naik ke v2
    conn = mysql.connector.connect(**config_master)
    cursor = conn.cursor()
    cursor.execute("UPDATE produk SET stok = 5, version = 2 WHERE id = 1")
    conn.commit()
    cursor.close()
    conn.close()
    print("Master : Stok diupdate menjadi 5 (Version: 2)")

    # Slave 1 naik ke v2
    conn = mysql.connector.connect(**config_slave_1)
    cursor = conn.cursor()
    cursor.execute("UPDATE produk SET stok = 5, version = 2 WHERE id = 1")
    conn.commit()
    cursor.close()
    conn.close()
    print("Slave 1: Replikasi Berhasil (Version: 2) -> FRESH")
    print("Slave 2: Menghadapi Latensi Jaringan... (Masih Version: 1) -> STALE")


# ==================== KONDISI 1: TANPA LOAD BALANCER PINTAR ====================
def tanpa_load_balancer_read(request_id):
    print(f"\n[Request #{request_id} - TANPA LOAD BALANCER] Membaca data produk...")
    print("Sistem tradisional langsung melempar rute ke Slave 2 berdasarkan antrean...")
    
    # Tanpa cek versi, langsung tembak Slave 2
    conn = mysql.connector.connect(**config_slave_2)
    cursor = conn.cursor()
    cursor.execute("SELECT nama_produk, stok, version FROM produk WHERE id = 1")
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    
    print(f"❌ Hasil Dibaca dari [Slave 2]: {data[0]} | Stok: {data[1]} | Data Version: v{data[2]}")
    print("⚠️ KESALAHAN: User menerima data kedaluwarsa (Stok harusnya 5, tapi terbaca 10)!")


# ==================== KONDISI 2: PAKAI LOAD BALANCER PINTAR ====================
def dengan_load_balancer_read(request_id):
    print(f"\n[Request #{request_id} - PAKAI LOAD BALANCER PINTAR] Membaca data produk...")
    
    def dapatkan_versi(config):
        try:
            conn = mysql.connector.connect(**config)
            cursor = conn.cursor()
            cursor.execute("SELECT version FROM produk WHERE id = 1")
            res = cursor.fetchone()
            cursor.close()
            conn.close()
            return res[0] if res else 0
        except: return -1

    versi_master = dapatkan_versi(config_master)
    versi_slave_2 = dapatkan_versi(config_slave_2)
    
    target_slave = "Slave 2"
    config_target = config_slave_2
    
    # Logika Cek Freshness
    if versi_slave_2 < versi_master:
        print(f"⚠️ [ALARM] Slave 2 terdeteksi STALE (v{versi_slave_2} < v{versi_master})!")
        print("-> Mengalihkan rute otomatis ke Slave 1 yang KONSISTEN.")
        config_target = config_slave_1
        target_slave = "Slave 1"

    conn = mysql.connector.connect(**config_target)
    cursor = conn.cursor()
    cursor.execute("SELECT nama_produk, stok, version FROM produk WHERE id = 1")
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    print(f"✅ Hasil Dibaca dari [{target_slave}]: {data[0]} | Stok: {data[1]} | Data Version: v{data[2]}")


# ==================== RUN SIMULASI PERBANDINGAN ====================
if __name__ == "__main__":
    inisialisasi_tabel_di_semua_db()
    simulasikan_update_dan_replikasi()
    
    # 1. Jalankan tes KONDISI PERTAMA (Sistem Lama / Tanpa Load Balancer Pintar)
    tanpa_load_balancer_read(request_id=1)
    
    print("\n" + "="*50 + "\n")
    
    # 2. Jalankan tes KONDISI KEDUA (Sistem Baru / Pakai Load Balancer Pintar)
    dengan_load_balancer_read(request_id=2)