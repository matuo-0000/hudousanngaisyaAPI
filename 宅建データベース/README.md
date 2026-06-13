# 宅建データベース Django API

宅建業者CSVをDBへ取り込み、JSONで送られた宅建番号が存在するかを boolean で返す Django API です。

## セットアップ

デプロイ前提の構成です。ローカル用の仮DB設定は入れていません。

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py import_takken_csv --replace
gunicorn takken_api.wsgi:application
```

CSV取り込み中は50件ごとに進捗が出ます。

```text
50件入力 created=50 updated=0 skipped=0
100件入力 created=100 updated=0 skipped=0
```

表示間隔を変える場合:

```bash
python manage.py import_takken_csv --replace --progress-every 1000
```

## NeonDB / PostgreSQL設定

Django は NeonDB PostgreSQL を使う設定です。Neon の connection string を `DATABASE_URL` に入れてください。

Ubuntu / WSL:

```bash
export DJANGO_SECRET_KEY="replace-with-a-long-random-secret"
export DJANGO_DEBUG=false
export DJANGO_ALLOWED_HOSTS="example.com,www.example.com"
export DJANGO_CSRF_TRUSTED_ORIGINS="https://example.com,https://www.example.com"
export TAKKEN_API_KEY="replace-with-a-random-api-key"
export DATABASE_URL="postgresql://user:password@ep-example-pooler.us-east-1.aws.neon.tech/dbname?sslmode=require&channel_binding=require"
export POSTGRES_SSL_REQUIRE=true
export POSTGRES_DB="your_database_name"
export POSTGRES_USER="your_database_user"
export POSTGRES_PASSWORD="your_database_password"
export POSTGRES_HOST="ep-example.ap-southeast-1.aws.neon.tech"
export POSTGRES_PORT=5432
export POSTGRES_SSLMODE=require
export POSTGRES_CHANNEL_BINDING=require
export TAKKEN_UPDATE_TOKEN="replace-with-a-random-token"
```

Windows PowerShell:

```powershell
$env:DJANGO_SECRET_KEY="replace-with-a-long-random-secret"
$env:DJANGO_DEBUG="false"
$env:DJANGO_ALLOWED_HOSTS="example.com,www.example.com"
$env:DJANGO_CSRF_TRUSTED_ORIGINS="https://example.com,https://www.example.com"
$env:TAKKEN_API_KEY="replace-with-a-random-api-key"
$env:DATABASE_URL='postgresql://user:password@ep-example-pooler.us-east-1.aws.neon.tech/dbname?sslmode=require&channel_binding=require'
$env:POSTGRES_SSL_REQUIRE="true"
$env:POSTGRES_DB="your_database_name"
$env:POSTGRES_USER="your_database_user"
$env:POSTGRES_PASSWORD="your_database_password"
$env:POSTGRES_HOST="ep-example.ap-southeast-1.aws.neon.tech"
$env:POSTGRES_PORT="5432"
$env:POSTGRES_SSLMODE="require"
$env:POSTGRES_CHANNEL_BINDING="require"
$env:TAKKEN_UPDATE_TOKEN="replace-with-a-random-token"
```

`DATABASE_URL` がある場合はそれを使います。NeonDB では `sslmode=require&channel_binding=require` を入れてください。

PowerShell で `dj_database_url.UnknownSchemeError: Scheme '://' is unknown` が出る場合は、`DATABASE_URL` が壊れています。いったん消してから、NeonDB のURLをシングルクォートで入れ直してください。

```powershell
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
$env:DATABASE_URL='postgresql://user:password@host/neondb?sslmode=require&channel_binding=require'
```

Ubuntu / bash の場合:

```bash
unset DATABASE_URL
export DATABASE_URL='postgresql://user:password@host/neondb?sslmode=require&channel_binding=require'
python3 -c "import os; v=os.environ.get('DATABASE_URL',''); print(v[:13], v.startswith('postgresql://'))"
```

## 存在確認API

`POST /api/license/exists/`

ヘッダー:

```http
X-API-Key: TAKKEN_API_KEYの値
Content-Type: application/json
```

```json
{
  "license_number": "(17)第000100号"
}
```

レスポンス:

```json
{
  "exists": true,
  "count": 1,
  "results": [
    {
      "id": 1,
      "license_authority": "青森県",
      "license_number": "(17)第000100号",
      "company_name": "長成不動産株式会社",
      "representative": "渋谷　東一",
      "office": "本店",
      "location": "青森県弘前市大字御幸町１２－１",
      "detail_id": "02000100",
      "updated_at": "2026-05-10T00:00:00+09:00"
    }
  ]
}
```

`takken_number` または `宅建番号` というキーでも送れます。
`000100` のような番号部分だけ、または `detail_id` の値でも照合します。

免許行政庁も絞りたい場合:

```json
{
  "license_number": "000100",
  "license_authority": "青森県"
}
```

## 手動更新

国交省サイトをスクレイピングしてCSVを作り直し、DBへ取り込みます。

```powershell
python manage.py update_takken
```

このコマンドは内部で `takken.py` を実行して `takken_companies.csv` を作り直し、その後 NeonDB へ取り込みます。

テスト用に範囲を絞る場合:

```powershell
python manage.py update_takken --start-no 1 --end-no 1000
```

途中で止まった場合、既存CSVへ続きを追記できます。例: `800000` から再開する場合:

```powershell
python manage.py update_takken --start-no 800000 --append --keep-old
```

## 更新開始API

`POST /api/takken/update/`

```json
{}
```

`takken_api/settings.py` の `TAKKEN_UPDATE_TOKEN` に値を入れた場合は、同じ token をJSONに入れてください。

```json
{
  "token": "your-token"
}
```

## デプロイ

本番デプロイ手順は `DEPLOY.md` を見てください。

AWS Elastic Beanstalk 用の設定も追加済みです。
AWS の具体的な設定手順は `AWS_SETUP.md` を見てください。
Ubuntu / WSL でローカル実行する手順は `UBUNTU_LOCAL.md` を見てください。
