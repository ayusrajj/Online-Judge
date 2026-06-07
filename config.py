import os
from dotenv import load_dotenv
load_dotenv()

class Config:
    MYSQL_HOST     = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER     = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'password')
    MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'online_judge')
    SECRET_KEY     = os.getenv('SECRET_KEY', 'dev-secret-key')
    JUDGE_BINARY   = os.getenv('JUDGE_BINARY', './oj_judge')
