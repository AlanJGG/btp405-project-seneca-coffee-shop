# Seneca Coffee Shop

---

## How to run

### Virtual env

python3 -m venv venv
venv\Scripts\activate | source venv/bin/activate

### Install dependencies

pip install -r requirements.txt

### Create db if there is no db.sqlite3 file

python manage.py migrate

### Create admin (optional)

python manage.py createsuperuser

### Run server

python manage.py runserver
