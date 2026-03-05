# Cakefy public deploy

## Quick deploy on Render

1. Push this project to GitHub.
2. In Render create a new **Web Service** from the repo.
3. Build command:
   `pip install -r requirements.txt`
4. Start command:
   `python manage.py migrate && python manage.py collectstatic --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
5. Add environment variables:
   - `SECRET_KEY` = random long string
   - `DEBUG` = `False`
   - `ALLOWED_HOSTS` = your-domain.onrender.com
   - `CSRF_TRUSTED_ORIGINS` = https://your-domain.onrender.com
   - `OPENAI_API_KEY` = your key (optional for AI chat)
   - `OPENAI_MODEL` = gpt-4o-mini (optional)

## Optional PostgreSQL

If you attach PostgreSQL, set:
- `DATABASE_URL` (from provider)
- `DB_SSL_REQUIRE` = `True`

## Create admin user

After first deploy, run in Render shell:
`python manage.py createsuperuser`
