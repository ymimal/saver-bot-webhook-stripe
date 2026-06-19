# Stripe Webhook Service for Render.com

This is a **minimal Flask service** designed to handle Stripe webhooks separately from the main bot.

## Why Split?

- Main bot runs on your VPS
- Webhook runs on Render.com (better for receiving webhooks)
- Both share the same MongoDB

## Files

- `app.py` → Main webhook handler
- `requirements.txt` → Dependencies
- `render.yaml` → Render configuration
- `.env.example` → Example environment variables

## Deployment on Render.com

### Step 1: Create New Web Service on Render

1. Go to [https://render.com](https://render.com)
2. Click **New +** → **Web Service**
3. Connect your GitHub repository (or upload this folder)
4. Fill in the following:

| Field              | Value                              |
|--------------------|------------------------------------|
| **Name**           | `saver-bot-webhook`                |
| **Environment**    | `Python`                           |
| **Region**         | Oregon (or closest)                |
| **Branch**         | `main`                             |
| **Build Command**  | `pip install -r requirements.txt`  |
| **Start Command**  | `gunicorn app:app`                 |

### Step 2: Add Environment Variables

Go to **Environment** tab and add these variables:

| Key                       | Description                              | Example                              |
|---------------------------|------------------------------------------|--------------------------------------|
| `STRIPE_SECRET_KEY`       | Your Stripe Secret Key                   | `sk_live_...`                        |
| `STRIPE_WEBHOOK_SECRET`   | Stripe Webhook Signing Secret            | `whsec_...`                          |
| `MONGO_DB`                | MongoDB Connection String                | `mongodb+srv://...`                  |
| `BOT_TOKEN`               | Your Telegram Bot Token                  | `123456:ABC...`                      |

### Step 3: Deploy

Click **Create Web Service**.

After deployment, your webhook URL will be:
```
https://saver-bot-webhook.onrender.com/stripe-webhook
```

## Configure Stripe Dashboard

1. Go to [Stripe Dashboard](https://dashboard.stripe.com)
2. Navigate to **Developers** → **Webhooks**
3. Click **Add endpoint**
4. Set **Endpoint URL** to:
   ```
   https://saver-bot-webhook.onrender.com/stripe-webhook
   ```
5. Select event: `checkout.session.completed`
6. Save

## How It Works

1. User uses `/pay` on main bot (VPS)
2. User completes payment on Stripe
3. Stripe sends webhook to this Render service
4. This service:
   - Updates premium status in MongoDB
   - Sends notification to the user via Telegram

## Notes

- This service does **not** need to run the main bot.
- Make sure both services use the **same MongoDB** database.
- On free Render plan, the service may sleep. Consider upgrading for production use.

## Testing

You can test locally:

```bash
pip install -r requirements.txt
export $(cat .env | xargs)
python app.py
```

Then use Stripe CLI to test webhooks.

---

**Created for Save Restricted Content Bot v2 - Stripe Split Setup**
