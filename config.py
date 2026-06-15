import os
import secrets

# Ambil path direktori utama aplikasi (eduquiz/)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    """
    Konfigurasi Dasar/Global (Base Configuration).
    Semua environment akan mewarisi pengaturan dari kelas ini.
    """
    # Keamanan Sesi & Cookie (Wajib untuk Session Login & Flash Messages)
    # Menggunakan environment variable jika tersedia, jika tidak akan generate otomatis secara aman
    SECRET_KEY = os.environ.get('SECRET_KEY', secrets.token_hex(32))
    
    # Pengaturan Default Database SQLite
    DB_DIR = os.path.join(BASE_DIR, 'database')
    DATABASE = os.environ.get('DATABASE_URL', os.path.join(DB_DIR, 'eduquiz.db'))
    
    # Durasi Sesi Login (Admin & Peserta) dalam menit
    PERMANENT_SESSION_LIFETIME = 180  # Sesi aktif selama 3 jam
    
    # Pengaturan Tambahan untuk Keamanan Sesi Cookie
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'


class DevelopmentConfig(Config):
    """Konfigurasi Khusus untuk Tahap Pengembangan (Development)."""
    DEBUG = True
    ENV = 'development'


class TestingConfig(Config):
    """Konfigurasi Khusus untuk Otomatisasi Pengujian (Testing)."""
    TESTING = True
    DEBUG = True
    # Menggunakan database in-memory agar testing berjalan cepat tanpa merusak data asli
    DATABASE = ':memory:'


class ProductionConfig(Config):
    """Konfigurasi Khusus untuk Server Live (Production)."""
    DEBUG = False
    TESTING = False
    ENV = 'production'
    
    # Di Production, Secret Key WAJIB didefinisikan di environment sistem demi keamanan
    @property
    def SECRET_KEY(self):
        secret = os.environ.get('SECRET_KEY')
        if not secret:
            raise ValueError("Kritikal: SECRET_KEY harus diatur di Environment Variable Server!")
        return secret


# Mapping dictionary untuk memudahkan pemanggilan konfigurasi di app.py
config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}