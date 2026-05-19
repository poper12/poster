from pyrogram import Client, filters
from config import TOKEN, API_ID, API_HASH
import os

print("=" * 60)
print("DIAGNOSTIC BOT - Testing Connection")
print("=" * 60)

# Check credentials
print("\n[1] Checking credentials...")
print(f"TOKEN exists: {bool(TOKEN)}")
print(f"TOKEN length: {len(TOKEN) if TOKEN else 0}")
print(f"API_ID: {API_ID}")
print(f"API_HASH exists: {bool(API_HASH)}")

if not TOKEN or not API_ID or not API_HASH:
    print("\n❌ ERROR: Missing credentials in config.py")
    print("   Please check your config.py file")
    exit(1)

print("✅ Credentials look OK\n")

# Your admin IDs
ADMINS = [8523782878, 5779295913]

print(f"[2] Admin IDs: {ADMINS}\n")

# Create client
print("[3] Creating Pyrogram client...")
app = Client("banner_test", bot_token=TOKEN, api_id=API_ID, api_hash=API_HASH)

# Test command - responds to ANYONE (for testing)
@app.on_message(filters.command("test"))
async def test_command(client, message):
    user_id = message.from_user.id
    print(f"\n✅ RECEIVED /test from user {user_id}")
    await message.reply(f"✅ Bot is working!\n\nYour ID: {user_id}\nAdmin: {user_id in ADMINS}")

# Start command - responds to ANYONE (for testing)
@app.on_message(filters.command("start"))
async def start_command(client, message):
    user_id = message.from_user.id
    print(f"\n✅ RECEIVED /start from user {user_id}")
    await message.reply(
        f"🤖 **Bot is ONLINE!**\n\n"
        f"Your ID: `{user_id}`\n"
        f"Admin: {'✅ Yes' if user_id in ADMINS else '❌ No'}\n\n"
        f"Send /test to test"
    )

# Catch ALL messages (for debugging)
@app.on_message(filters.text)
async def catch_all(client, message):
    user_id = message.from_user.id
    text = message.text
    print(f"\n📨 Message from {user_id}: {text}")

print("[4] Handlers registered\n")
print("=" * 60)
print("Starting bot...")
print("=" * 60)
print()

if __name__ == "__main__":
    try:
        print("⏳ Connecting to Telegram...")
        app.run()
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        print(traceback.format_exc())
