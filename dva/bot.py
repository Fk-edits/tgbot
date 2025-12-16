from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
import re
from datetime import datetime

TOKEN = "8367238881:AAHWJi1VdUcawrHlG-u42x_pJSmkxzgmvW0"

pending_forms = {}  # user_id -> form_text
deals = {}          # deal_id -> deal_info
closed_deals = {}   # deal_id -> deal_info
deal_counter = 1

# --- HELP / START ---
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📘 DVA Bot — Quick Help\n\n"
        "Submit a deal (users):\n"
        "Send /form to get the template.\n"
        "Copy it, fill it, and post in the group.\n\n"
        "Approve a deal (admins): reply to the user's filled form and send:\n"
        "/add <amount>\n\n"
        "Close a deal (admins): reply to the deal message or use /close <DealID>\n"
        "Other commands:\n"
        "/deals - list active deals\n"
        "/status - admin only: show closed deals\n"
        "/help - this message"
    )
    await update.message.reply_text(text)

# --- FORM TEMPLATE ---
async def form_template(update: Update, context: ContextTypes.DEFAULT_TYPE):
    template = (
        "@admin\n"
        "Seller: \n"
        "Buyer: \n"
        "Amount: \n"
        "More details ~"
    )
    await update.message.reply_text(
        "📋 Copy this template, fill it, and post in the group:\n\n" + template
    )

# --- CHECK IF ADMIN ---
async def is_group_admin(update: Update):
    chat = update.effective_chat
    user = update.effective_user
    if chat.type not in ['group', 'supergroup']:
        await update.message.reply_text("❌ This command works only in groups.")
        return False
    member = await chat.get_member(user.id)
    if member.status not in ['administrator', 'creator']:
        await update.message.reply_text("❌ You must be a group admin to do this.")
        return False
    return True

# --- APPROVE DEAL ---
async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global deal_counter
    if not await is_group_admin(update):
        return

    reply_to = update.message.reply_to_message
    if not reply_to:
        await update.message.reply_text("Reply to the user's filled form to approve a deal.")
        return

    form_text = reply_to.text
    seller_match = re.search(r"Seller:\s*@?(\S+)", form_text)
    buyer_match = re.search(r"Buyer:\s*@?(\S+)", form_text)
    amount = context.args[0] if context.args else None

    if not seller_match or not buyer_match:
        await update.message.reply_text("Cannot find Seller or Buyer in the form.")
        return
    if not amount:
        await update.message.reply_text("Usage: /add <amount>")
        return

    seller = seller_match.group(1)
    buyer = buyer_match.group(1)
    deal_id = f"DVA{deal_counter:04d}"
    deal_counter += 1

    deal_info = {
        "seller": seller,
        "buyer": buyer,
        "amount": amount,
        "by": update.effective_user.username or update.effective_user.first_name,
        "timestamp": datetime.now()
    }
    deals[deal_id] = deal_info

    msg = (
        "🤝 New Deal Created\n\n"
        f"🆔 Deal ID: {deal_id}\n"
        f"💰 Amount: {amount} $\n"
        f"👤 Buyer: @{buyer}\n"
        f"👨‍💼 Seller: @{seller}\n"
        f"🔐 Approved by: @{deal_info['by']}"
    )
    await update.message.reply_text(msg)

# --- CLOSE DEAL ---
async def close(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_group_admin(update):
        return

    deal_id = None
    if context.args:
        deal_id = context.args[0].upper()
    else:
        reply_to = update.message.reply_to_message
        if reply_to:
            match = re.search(r"🆔 Deal ID: (DVA\d+)", reply_to.text)
            if match:
                deal_id = match.group(1)

    if not deal_id or deal_id not in deals:
        await update.message.reply_text("Deal not found.")
        return

    deal_info = deals.pop(deal_id)
    closed_deals[deal_id] = deal_info

    msg = (
        f"🔒 DVA / Escrow Deal Completed\n\n"
        f"🆔 Deal ID: {deal_id}\n"
        f"💰 Amount: {deal_info['amount']} $\n"
        f"👨‍💼 Seller: @{deal_info['seller']}\n"
        f"👤 Buyer: @{deal_info['buyer']}\n"
        f"🔐 Approved by: @{deal_info['by']}\n\n"
        "✅ Transaction closed successfully!"
    )
    await update.message.reply_text(msg)

# --- LIST DEALS ---
async def deals_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not deals:
        await update.message.reply_text("No active deals in the group.")
        return
    text = "📄 Active Deals:\n"
    for d_id, info in deals.items():
        text += f"{d_id}: @{info['seller']} -> @{info['buyer']} | {info['amount']} $\n"
    await update.message.reply_text(text)

# --- STATUS ---
async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_group_admin(update):
        return
    text = f"📊 Closed deals: {len(closed_deals)}"
    await update.message.reply_text(text)

# --- MAIN ---
def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("start", help_cmd))
    app.add_handler(CommandHandler("form", form_template))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("close", close))
    app.add_handler(CommandHandler("deals", deals_list))
    app.add_handler(CommandHandler("status", status))
    app.run_polling()

if __name__ == "__main__":
    main()
