import os
import json
import logging
from flask import Flask, render_template, request, jsonify
import stripe
from config import STRIPE_WEBHOOK_SECRET, STRIPE_SECRET_KEY
from datetime import datetime, timedelta
from pymongo import MongoClient
from config import MONGO_DB

app = Flask(__name__)
stripe.api_key = STRIPE_SECRET_KEY

# Sync Mongo client for webhook
if MONGO_DB:
    mongo_client = MongoClient(MONGO_DB)
    mongo_db = mongo_client["premium"]
    premium_collection = mongo_db["premium_db"]
else:
    premium_collection = None

logger = logging.getLogger(__name__)


@app.route("/")
def welcome():
    return render_template("welcome.html")


@app.route("/webhook/stripe", methods=["POST"])
def stripe_webhook():
    payload = request.get_data(as_text=True)
    sig_header = request.headers.get("Stripe-Signature")
    
    if not STRIPE_WEBHOOK_SECRET:
        logger.warning("STRIPE_WEBHOOK_SECRET not set")
        return jsonify({"status": "error", "message": "Webhook secret not configured"}), 400
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        logger.error("Invalid payload")
        return jsonify({"status": "error"}), 400
    except stripe.error.SignatureVerificationError:
        logger.error("Invalid signature")
        return jsonify({"status": "error"}), 400
    
    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        user_id = session.get("metadata", {}).get("user_id")
        plan_type = session.get("metadata", {}).get("plan_type", "1month")
        
        if user_id:
            user_id = int(user_id)
            if plan_type == "1year":
                expire_date = datetime.utcnow() + timedelta(days=365)
            elif plan_type == "3month":
                expire_date = datetime.utcnow() + timedelta(days=90)
            else:
                expire_date = datetime.utcnow() + timedelta(days=30)
            
            if premium_collection is not None:
                try:
                    premium_collection.update_one(
                        {"_id": user_id},
                        {"$set": {"expire_date": expire_date}},
                        upsert=True
                    )
                    logger.info(f"Premium activated for user {user_id} via Stripe ({plan_type})")
                except Exception as e:
                    logger.error(f"DB update error: {e}")
    
    return jsonify({"status": "success"}), 200


@app.route("/success")
def payment_success():
    return "✅ Payment successful! Your premium will be activated shortly. Check /myplan in the bot."


@app.route("/cancel")
def payment_cancel():
    return "Payment cancelled. You can try again with /pay in the bot."


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host="0.0.0.0", port=port)
