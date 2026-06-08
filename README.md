## ⚙️ Running Locally

```bash
# Clone the repo
git clone https://github.com/DavMarinho/littlelemon-api.git
cd littlelemon-api

# Install dependencies
pipenv install

# Activate virtual environment
pipenv shell

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start server
python manage.py runserver
```

## 🔐 Authentication

All endpoints require a token. After login, include the header:

## 📚 Certificate

This project was developed as the capstone for the
[Meta Back-End Developer Professional Certificate](https://www.coursera.org/professional-certificates/meta-back-end-developer) on Coursera.

---

Developed by [Davi Marinho](https://github.com/DavMarinho)