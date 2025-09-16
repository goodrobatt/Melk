# فایل 
import sqlite3
import logging
from datetime import datetime
import jdatetime  # برای تاریخ شمسی

# تنظیمات لاگ
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

DB_NAME = "property_bot.db"

def create_connection():
    """ایجاد connection به دیتابیس"""
    try:
        conn = sqlite3.connect(DB_NAME)
        return conn
    except sqlite3.Error as e:
        logger.error(f"خطا در اتصال به دیتابیس: {e}")
    return None

def create_tables():
    """ایجاد جداول مورد نیاز در دیتابیس"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            
            # جدول کاربران
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # جدول ادمین‌ها
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS admins (
                    admin_id INTEGER PRIMARY KEY,
                    user_id INTEGER UNIQUE,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            ''')
            
            # جدول ملک‌ها
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS properties (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    deal_type TEXT NOT NULL,
                    price INTEGER NOT NULL,
                    size INTEGER,
                    rooms INTEGER,
                    location TEXT,
                    exact_address TEXT,
                    general_location TEXT,
                    description TEXT,
                    contact_info TEXT,
                    photos TEXT,
                    status TEXT DEFAULT 'available',
                    created_by INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (created_by) REFERENCES users (user_id)
                )
            ''')
            
            # جدول استعلام‌ها
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS inquiries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    property_id INTEGER,
                    message TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users (user_id),
                    FOREIGN KEY (property_id) REFERENCES properties (id)
                )
            ''')
            
            conn.commit()
            logger.info("جداول دیتابیس با موفقیت ایجاد شدند")
            
        except sqlite3.Error as e:
            logger.error(f"خطا در ایجاد جداول: {e}")
        finally:
            conn.close()
    else:
        logger.error("ایجاد connection به دیتابیس ناموفق بود")

def get_persian_date(date_string):
    """تبدیل تاریخ به شمسی"""
    try:
        from config import JALALI_DATE
        if not JALALI_DATE:
            return date_string[:10]
        
        date_obj = datetime.strptime(date_string[:10], "%Y-%m-%d")
        jalali_date = jdatetime.date.fromgregorian(date=date_obj)
        return jalali_date.strftime("%Y/%m/%d")
    except:
        return date_string[:10]

def add_user(user_id, username, first_name, last_name):
    """افزودن کاربر جدید به دیتابیس"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
            ''', (user_id, username, first_name, last_name))
            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"خطا در افزودن کاربر: {e}")
        finally:
            conn.close()

def add_admin(user_id):
    """افزودن ادمین جدید"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO admins (user_id)
                VALUES (?)
            ''', (user_id,))
            conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"خطا در افزودن ادمین: {e}")
            return False
        finally:
            conn.close()
    return False

def is_admin(user_id):
    """بررسی آیا کاربر ادمین است یا نه"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM admins WHERE user_id = ?', (user_id,))
            result = cursor.fetchone()
            return result is not None
        except sqlite3.Error as e:
            logger.error(f"خطا در بررسی ادمین: {e}")
            return False
        finally:
            conn.close()
    return False

def get_stats():
    """دریافت آمار ربات"""
    conn = create_connection()
    stats = {'total_users': 0, 'total_properties': 0, 'active_users': 0}
    
    if conn is not None:
        try:
            cursor = conn.cursor()
            
            # تعداد کل کاربران
            cursor.execute('SELECT COUNT(*) FROM users')
            stats['total_users'] = cursor.fetchone()[0]
            
            # تعداد کل ملک‌ها
            cursor.execute('SELECT COUNT(*) FROM properties')
            stats['total_properties'] = cursor.fetchone()[0]
            
            # کاربران فعال (اخرین فعالیت در 24 ساعت گذشته)
            cursor.execute('SELECT COUNT(*) FROM users WHERE last_activity > datetime("now", "-1 day")')
            stats['active_users'] = cursor.fetchone()[0]
            
        except sqlite3.Error as e:
            logger.error(f"خطا در دریافت آمار: {e}")
        finally:
            conn.close()
    
    return stats

def add_property(property_data):
    """افزودن ملک جدید به دیتابیس"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO properties 
                (type, deal_type, price, size, rooms, location, exact_address, general_location, description, contact_info, photos, created_by)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                property_data['type'],
                property_data['deal_type'],
                property_data['price'],
                property_data['size'],
                property_data['rooms'],
                property_data['location'],
                property_data['exact_address'],
                property_data['general_location'],
                property_data['description'],
                property_data['contact_info'],
                property_data['photos'],
                property_data['created_by']
            ))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.Error as e:
            logger.error(f"خطا در افزودن ملک: {e}")
            return None
        finally:
            conn.close()
    return None

def get_all_properties():
    """دریافت تمامی ملک‌ها"""
    conn = create_connection()
    properties = []
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM properties ORDER BY created_at DESC
            ''')
            properties = cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"خطا در دریافت ملک‌ها: {e}")
        finally:
            conn.close()
    return properties

def search_properties(filters):
    """جستجوی ملک‌ها بر اساس فیلترها"""
    conn = create_connection()
    properties = []
    
    if conn is not None:
        try:
            cursor = conn.cursor()
            
            # ساخت کوئری دینامیک بر اساس فیلترهای موجود
            query = "SELECT * FROM properties WHERE 1=1"
            params = []
            
            if filters.get('type'):
                query += " AND type = ?"
                params.append(filters['type'])
            
            if filters.get('deal_type'):
                query += " AND deal_type = ?"
                params.append(filters['deal_type'])
            
            if filters.get('min_price'):
                query += " AND price >= ?"
                params.append(filters['min_price'])
            
            if filters.get('max_price'):
                query += " AND price <= ?"
                params.append(filters['max_price'])
            
            if filters.get('min_size'):
                query += " AND size >= ?"
                params.append(filters['min_size'])
            
            if filters.get('max_size'):
                query += " AND size <= ?"
                params.append(filters['max_size'])
            
            if filters.get('rooms'):
                query += " AND rooms = ?"
                params.append(filters['rooms'])
            
            if filters.get('location'):
                query += " AND location LIKE ?"
                params.append(f'%{filters["location"]}%')
            
            # فقط ملک‌های available را نشان بده
            query += " AND status = 'available'"
            
            query += " ORDER BY created_at DESC"
            
            cursor.execute(query, params)
            properties = cursor.fetchall()
            
        except sqlite3.Error as e:
            logger.error(f"خطا در جستجوی ملک‌ها: {e}")
        finally:
            conn.close()
    
    return properties

def get_property_by_id(property_id):
    """دریافت ملک بر اساس ID"""
    conn = create_connection()
    property_data = None
    
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM properties WHERE id = ?', (property_id,))
            property_data = cursor.fetchone()
        except sqlite3.Error as e:
            logger.error(f"خطا در دریافت ملک: {e}")
        finally:
            conn.close()
    
    return property_data

def get_all_admins():
    """دریافت لیست تمام ادمین‌ها"""
    conn = create_connection()
    admins = []
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT admins.user_id, users.username, users.first_name, users.last_name, admins.created_at
                FROM admins
                JOIN users ON admins.user_id = users.user_id
                ORDER BY admins.created_at DESC
            ''')
            admins = cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"خطا در دریافت لیست ادمین‌ها: {e}")
        finally:
            conn.close()
    return admins

def remove_admin(user_id):
    """حذف ادمین"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM admins WHERE user_id = ?', (user_id,))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"خطا در حذف ادمین: {e}")
            return False
        finally:
            conn.close()
    return False

def get_user_by_id(user_id):
    """دریافت اطلاعات کاربر بر اساس ID"""
    conn = create_connection()
    user = None
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
            user = cursor.fetchone()
        except sqlite3.Error as e:
            logger.error(f"خطا در دریافت کاربر: {e}")
        finally:
            conn.close()
    return user

def add_user_if_not_exists(user_id, username, first_name, last_name):
    """افزودن کاربر به دیتابیس اگر وجود ندارد"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
            ''', (user_id, username, first_name, last_name))
            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"خطا در افزودن کاربر: {e}")
        finally:
            conn.close()
}

def update_property_status(property_id, new_status):
    """به روزرسانی وضعیت ملک"""
    conn = create_connection()
    if conn is not None:
        try:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE properties 
                SET status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (new_status, property_id))
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            logger.error(f"خطا در به روزرسانی وضعیت ملک: {e}")
            return False
        finally:
            conn.close()
    return False

def get_available_properties(filters=None):
    """دریافت فقط ملک‌های available"""
    if filters is None:
        filters = {}
    filters['status'] = 'available'
    return search_properties(filters)

# ایجاد جداول هنگام import شدن این فایل
create_tables()

# افزودن ادمین اصلی (خودتان) به دیتابیس هنگام اولین اجرا
try:
    from config import ADMIN_USER_ID
    add_admin(ADMIN_USER_ID)
    logger.info(f"ادمین اصلی با ID {ADMIN_USER_ID} افزوده شد")
except:
    logger.warning("امکان افزودن ادمین اصلی وجود ندارد. مطمئن شوید config.py را تنظیم کرده‌اید.")
