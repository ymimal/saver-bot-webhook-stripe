import os
import stripe
import pymongo
import requests
from datetime import datetime, timedelta
from flask import Flask, request, jsonify

# Load environment variables
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")
MONGO_DB = os.getenv("MONGO_DB")
BOT_TOKEN = os.getenv("BOT_TOKEN")

app = Flask(__name__)

@app.route("/")
def home():
    return "✅ Stripe Webhook Service is Running (Render)"

@app.route('/stripe-webhook', methods=['POST'])
def stripe_webhook():
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get('Stripe-Signature')

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        print("Invalid payload")
        return 'Invalid payload', 400
    except stripe.error.SignatureVerificationError:
        print("Invalid signature")
        return 'Invalid signature', 400

    # Handle successful checkout
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        metadata = session.get('metadata', {})
        user_id = metadata.get('user_id')
        plan = metadata.get('plan', '1_month')

        if user_id:
            try:
                user_id = int(user_id)
                days_map = {
                    "1_month": 30,
                    "3_months": 90,
                    "1_year": 365
                }
                days = days_map.get(plan, 30)
                expire_date = datetime.utcnow() + timedelta(days=days)

                # Update MongoDB
                client = pymongo.MongoClient(MONGO_DB)
                db = client["premium"]["premium_db"]
                db.update_one(
                    {"_id": user_id},
                    {"$set": {"expire_date": expire_date}},
                    upsert=True
                )
                print(f"Premium activated for user {user_id} until {expire_date}")

                # Send notification to user via Telegram
                plan_name = plan.replace("_", " ").title()
                message_text = (
                    f"🎉 <b>Payment Successful!</b>\n\n"
                    f"Your <b>{plan_name}</b> premium plan has been activated.\n"
                    f"Valid until: <b>{expire_date.strftime('%Y-%m-%d')}</b>\n\n"
                    f"Use /myplan to check your subscription."
                )
                requests.post(
                    f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
                    data={
                        "chat_id": user_id,
                        "text": message_text,
                        "parse_mode": "HTML"
                    },
                    timeout=10
                )
            except Exception as e:
                print(f"Error processing payment: {e}")

    return jsonify({'status': 'success'}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
