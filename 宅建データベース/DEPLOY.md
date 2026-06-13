# Deployment

This project is configured for deployment with NeonDB PostgreSQL.

## Required environment variables

Common settings:

```bash
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=example.com,www.example.com
DJANGO_CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
TAKKEN_API_KEY=replace-with-a-random-api-key
TAKKEN_UPDATE_TOKEN=replace-with-a-random-token
```

NeonDB connection:

```bash
DATABASE_URL=postgresql://user:password@ep-example-pooler.us-east-1.aws.neon.tech/dbname?sslmode=require&channel_binding=require
POSTGRES_SSL_REQUIRE=true
```

If your deploy platform cannot use `DATABASE_URL`, set the connection parts instead:

```bash
POSTGRES_DB=your_database_name
POSTGRES_USER=your_database_user
POSTGRES_PASSWORD=your_database_password
POSTGRES_HOST=ep-example.ap-southeast-1.aws.neon.tech
POSTGRES_PORT=5432
POSTGRES_SSLMODE=require
POSTGRES_CHANNEL_BINDING=require
```

Use the pooled Neon connection string for normal web/API traffic if Neon provides one. Keep `sslmode=require&channel_binding=require` in the URL.

## Release commands

Run these once on deploy or as release-phase commands:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py import_takken_csv --replace
```

## Web process

```bash
gunicorn takken_api.wsgi:application
```

## AWS Elastic Beanstalk

This repository includes Elastic Beanstalk config:

- `.ebextensions/01_django.config` runs migrations, collects static files, and imports the current CSV on deploy.
- `.platform/hooks/postdeploy/01_weekly_takken_update.sh` installs a weekly cron job that runs `python manage.py update_takken`.

Set these Elastic Beanstalk environment properties:

```bash
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=false
  DJANGO_ALLOWED_HOSTS=your-eb-domain.elasticbeanstalk.com,your-domain.com
  DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.com
  TAKKEN_API_KEY=replace-with-a-random-api-key
  DATABASE_URL=postgresql://user:password@ep-example-pooler.us-east-1.aws.neon.tech/dbname?sslmode=require&channel_binding=require
POSTGRES_SSL_REQUIRE=true
TAKKEN_UPDATE_TOKEN=replace-with-a-random-token
```

Use a single-instance environment if you rely on the built-in cron job. In a multi-instance environment, each instance can run the weekly job.

If you use the EB CLI:

```bash
eb init
eb create takken-api-prod --single
eb setenv DJANGO_SECRET_KEY="..." DJANGO_DEBUG=false DJANGO_ALLOWED_HOSTS="your-eb-domain.elasticbeanstalk.com,your-domain.com" DJANGO_CSRF_TRUSTED_ORIGINS="https://your-domain.com" TAKKEN_API_KEY="..." DATABASE_URL="your-neon-database-url" POSTGRES_SSL_REQUIRE=true TAKKEN_UPDATE_TOKEN="..."
eb deploy
```

Health check endpoints:

```text
/
/health/
```

See `AWS_SETUP.md` for the full AWS setup walkthrough.

## Weekly database refresh

Configure your hosting provider's scheduler or cron to run this once per week:

```bash
python manage.py update_takken
```

This command runs `takken.py` first to recreate `takken_companies.csv`, then imports that CSV into NeonDB.

The update API is also available:

```text
POST /api/takken/update/
```

Body:

```json
{
  "token": "TAKKEN_UPDATE_TOKEN value"
}
```
