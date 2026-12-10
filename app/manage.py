from dotenv import load_dotenv
from flask import Flask
from flask_mail import Mail
from flask_marshmallow import Marshmallow
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
import cloudinary
import os
from urllib.parse import quote_plus

# Baca .env sebelum os.getenv dipakai di bawah.
load_dotenv()

#Config Cloudinary
cloudinary.config(
  cloud_name = os.getenv('CLOUD_NAME'),
  api_key = os.getenv('API_KEY'),
  api_secret = os.getenv('API_SECRET'),
)
#Config Flask
picFolder = os.path.join('../assets','images')
picFolderTempate = os.path.join('../assets','/template/images')
DB_DATABASE = os.getenv('DB_DATABASE')
DB_USERNAME = os.getenv('DB_USERNAME')
DB_PASSWORD = os.getenv('DB_PASSWORD')
DB_HOST = os.getenv('DB_HOST')
app = Flask(__name__,template_folder='../view',static_folder = "../assets")
# DATABASE_URL dipakai untuk Neon: postgresql://user:pass@host/db?sslmode=require
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL') or 'postgresql://{}:{}@{}/{}'.format(quote_plus(DB_USERNAME or ''),quote_plus(DB_PASSWORD or ''),DB_HOST,DB_DATABASE)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# Neon memutus koneksi saat idle. Cek koneksi sebelum dipakai dan daur ulang berkala.
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 300,
    'connect_args': {'connect_timeout': 10},
}
app.config['JSON_SORT_KEYS'] = False
app.config['IMAGE_FOLDER'] = picFolder
app.config['IMAGE_FOLDER_TEMPLATE'] = picFolderTempate

app.config['MAIL_SERVER']= 'smtp.gmail.com'
app.config['MAIL_PORT'] = 465
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USE_SSL'] = True

db = SQLAlchemy(app)
ma = Marshmallow(app)
mail = Mail(app)
migrate = Migrate(app, db)



