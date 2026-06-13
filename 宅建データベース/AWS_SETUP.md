# AWS Elastic Beanstalk デプロイ手順

このプロジェクトは、AWS Elastic Beanstalk 上で Django API として動かし、データベースは NeonDB PostgreSQL を使う想定です。

## 1. 使うサービス

- AWS Elastic Beanstalk: Django API を動かす
- NeonDB: PostgreSQL データベース
- Elastic Beanstalk の cron: 毎週 `takken.py` を実行してDB更新

## 2. 必要なツールを入れる

ローカルPCに以下をインストールします。

- AWS CLI
- EB CLI
- Python

確認コマンド:

```bash
aws --version
eb --version
python --version
```

この3つが表示されればOKです。

## 3. AWS認証を設定する

AWS IAM で Elastic Beanstalk を操作できるユーザーを作り、アクセスキーを発行します。

そのあとローカルで実行します。

```bash
aws configure
```

入力例:

```text
AWS Access Key ID: 発行したアクセスキー
AWS Secret Access Key: 発行したシークレットキー
Default region name: us-east-1
Default output format: json
```

NeonDB が `us-east-1` なので、AWS もまずは `us-east-1` にしておくのがおすすめです。

## 4. Elastic Beanstalk を初期化する

このプロジェクトのフォルダで実行します。

```bash
eb init
```

選択内容:

```text
Region: us-east-1
Application name: takken-api
Platform: Python
SSH: 必要なら yes
```

SSH はトラブル調査したい場合だけ有効にすればOKです。

## 5. Beanstalk環境を作る

まずは単一インスタンスで作ります。

```bash
eb create takken-api-prod --single
```

単一インスタンスにする理由は、週次更新 cron が複数台で重複実行されるのを避けるためです。

## 6. 環境変数を設定する

NeonDB の接続URLや Django の秘密鍵を Elastic Beanstalk に設定します。

```bash
eb setenv \
  DJANGO_SECRET_KEY="長いランダム文字列" \
  DJANGO_DEBUG=false \
  DJANGO_ALLOWED_HOSTS="ElasticBeanstalkのドメイン" \
  DJANGO_CSRF_TRUSTED_ORIGINS="https://ElasticBeanstalkのドメイン" \
  TAKKEN_API_KEY="API呼び出し用のランダム文字列" \
  DATABASE_URL="NeonDBの接続URL" \
  POSTGRES_SSL_REQUIRE=true \
  TAKKEN_UPDATE_TOKEN="更新API用のランダム文字列"
```

例:

```bash
eb setenv \
  DJANGO_SECRET_KEY="change-me-to-a-long-random-secret" \
  DJANGO_DEBUG=false \
  DJANGO_ALLOWED_HOSTS="takken-api-prod.xxxxx.us-east-1.elasticbeanstalk.com" \
  DJANGO_CSRF_TRUSTED_ORIGINS="https://takken-api-prod.xxxxx.us-east-1.elasticbeanstalk.com" \
  TAKKEN_API_KEY="change-me-to-a-random-api-key" \
  DATABASE_URL="postgresql://user:password@host/neondb?sslmode=require&channel_binding=require" \
  POSTGRES_SSL_REQUIRE=true \
  TAKKEN_UPDATE_TOKEN="change-me-to-a-random-token"
```

注意:

- `DATABASE_URL` には NeonDB の接続URLを入れます。
- パスワードを Git に書かないでください。
- `DJANGO_ALLOWED_HOSTS` には API のドメインを入れます。
- `DJANGO_CSRF_TRUSTED_ORIGINS` は `https://` 付きで入れます。
- PowerShell でローカル実行するとき、NeonDB の `DATABASE_URL` はシングルクォートで囲むと安全です。

## 7. デプロイする

```bash
eb deploy
```

デプロイ時に、このプロジェクトの `.ebextensions/01_django.config` により以下が自動実行されます。

```bash
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py import_takken_csv --replace
```

つまり、デプロイ時に:

1. NeonDB にテーブルを作る
2. 静的ファイルを集める
3. 現在の `takken_companies.csv` をDBに取り込む

ところまで進みます。

## 8. 動作確認する

ヘルスチェック:

```bash
curl https://ElasticBeanstalkのドメイン/health/
```

期待するレスポンス:

```json
{"status":"ok"}
```

宅建番号の存在確認:

```bash
curl -X POST https://ElasticBeanstalkのドメイン/api/license/exists/ \
  -H "Content-Type: application/json" \
  -H "X-API-Key: API呼び出し用のランダム文字列" \
  -d '{"license_number":"000100"}'
```

期待するレスポンス例:

```json
{
  "exists": true,
  "count": 1,
  "results": [
    {
      "license_authority": "青森県",
      "license_number": "(17)第000100号",
      "company_name": "長成不動産株式会社",
      "office": "本店",
      "location": "青森県弘前市大字御幸町１２－１"
    }
  ]
}
```

## 9. 毎週更新について

デプロイ後、`.platform/hooks/postdeploy/01_weekly_takken_update.sh` が cron を登録します。

毎週日曜 18:00 UTC に以下が実行されます。

```bash
python manage.py update_takken
```

このコマンドの流れ:

1. `takken.py` を実行
2. `takken_companies.csv` を作り直す
3. CSVを NeonDB に取り込む
4. APIの検索対象データが更新される

## 10. よく使うコマンド

環境状態を見る:

```bash
eb status
```

ログを見る:

```bash
eb logs
```

再デプロイ:

```bash
eb deploy
```

環境変数を見る:

```bash
eb printenv
```

環境を開く:

```bash
eb open
```

## 11. 注意点

- 複数インスタンス構成にすると、週次更新が複数台で動く可能性があります。
- 最初は `eb create takken-api-prod --single` が安全です。
- 本番では NeonDB のパスワードをチャットやファイルに残さないでください。
- 以前チャットに貼った NeonDB パスワードは、可能なら Neon 側で再発行してください。
