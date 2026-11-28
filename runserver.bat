@echo off
cd /d D:\database

call venv\Scripts\activate.bat

python manage.py runserver 0.0.0.0:8000