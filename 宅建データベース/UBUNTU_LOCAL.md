# Ubuntu / WSL でローカル実行する手順

この手順は、Windows の VS Code から Ubuntu / WSL 上でこのプロジェクトを動かすためのものです。

## 1. Ubuntu を入れる

PowerShell を管理者で開いて実行します。

```powershell
wsl --install -d Ubuntu
```

インストール後、PCを再起動するように言われた場合は再起動してください。

確認:

```powershell
wsl --list --verbose
```

`Ubuntu` が表示されればOKです。

## 2. Ubuntu に入る

```powershell
wsl -d Ubuntu
```

## 3. プロジェクトへ移動する

Ubuntuのターミナルで実行します。

```bash
cd /mnt/c/Users/manbo/Desktop/宅建データベース
```

## 4. Python環境を準備する

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 5. 環境変数を設定する

NeonDB の接続URLは実際の値に置き換えてください。

```bash
export DJANGO_SECRET_KEY='local-test-secret-not-for-production'
export DJANGO_DEBUG=false
export DJANGO_ALLOWED_HOSTS='localhost,127.0.0.1'
export DJANGO_CSRF_TRUSTED_ORIGINS='http://localhost:8000,http://127.0.0.1:8000'
export TAKKEN_API_KEY='local-test-api-key'
export DATABASE_URL='postgresql://user:password@host/neondb?sslmode=require&channel_binding=require'
export POSTGRES_SSL_REQUIRE=true
```

毎回 `export` するのが面倒な場合は、このプロジェクト直下に `.env` を作ってください。`.env` は Git とデプロイ対象から除外しています。

```bash
cat > .env <<'EOF'
DJANGO_SECRET_KEY=local-test-secret-not-for-production
DJANGO_DEBUG=false
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
TAKKEN_API_KEY=local-test-api-key
DATABASE_URL=postgresql://user:password@host/neondb?sslmode=require&channel_binding=require
POSTGRES_SSL_REQUIRE=true
EOF
```

作ったあと、壊れた環境変数が残っている場合は消します。

```bash
unset DATABASE_URL
```

## 6. NeonDBにテーブルを作る

```bash
python manage.py migrate --noinput
```

## 7. takken.py からCSVを作り直してNeonDBへ取り込む

```bash
python manage.py update_takken
```

このコマンドは時間がかかります。

流れ:

1. `takken.py` を実行
2. `takken_companies.csv` を作り直す
3. NeonDB のデータを入れ替える

## 8. APIをローカル起動する

```bash
python manage.py runserver 0.0.0.0:8000
```

Windows側ブラウザまたは別ターミナルから確認:

```bash
curl -X POST http://127.0.0.1:8000/api/license/exists/ \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: local-test-api-key' \
  -d '{"license_number":"000100"}'
```

期待するレスポンス:

```json
{"exists":true}
```
