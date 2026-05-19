from pyrogram import Client, filters
from config import TOKEN, API_ID, API_HASH
from banner import render
import os
import logging
import json
from threading import Thread
from flask import Flask

# MINIMAL LOGGING
logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# OWNER ID - Change this to YOUR user ID!
OWNER_ID = 5543390445  # ⚠️ CHANGE THIS TO YOUR ID!

# Admin list file
ADMINS_FILE = "admins.json"

# Load admins from file
def load_admins():
    if os.path.exists(ADMINS_FILE):
        try:
            with open(ADMINS_FILE, 'r') as f:
                admins = json.load(f)
                print(f"✅ Loaded {len(admins)} admins from file")
                return admins
        except:
            pass
    # Default admins
    default_admins = [8523782878, 5779295913, 1302933634, 1335306418, 7002247408, 5280269345, 7741002148, 1394188404, 6907806722, 6558061813, 6321064549, 7819500593, 8322089104, 5543390445]
    save_admins(default_admins)
    return default_admins

def save_admins(admins):
    with open(ADMINS_FILE, 'w') as f:
        json.dump(admins, f, indent=2)
    print(f"💾 Saved {len(admins)} admins to file")

# Load admins on startup
ADMINS = load_admins()

# Flask app
flask_app = Flask(__name__)
import logging as flask_logging
flask_log = flask_logging.getLogger('werkzeug')
flask_log.setLevel(flask_logging.ERROR)

@flask_app.route('/')
def home():
    return "Bot is running!"

@flask_app.route('/healthz')
def health():
    return "OK", 200

def run_flask():
    port = int(os.environ.get('PORT', 8080))
    flask_app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)

flask_thread = Thread(target=run_flask, daemon=True)
flask_thread.start()

# Create Pyrogram client
app = Client("banner", bot_token=TOKEN, api_id=API_ID, api_hash=API_HASH)

print("✅ Bot started! Send /start to test.")
print(f"👑 Owner ID: {OWNER_ID}")
print(f"📊 Total Admins: {len(ADMINS)}")
print("=" * 50)

# Helper function for custom branding
async def ask_branding(client, chat_id, mode_name):
    branding = await client.ask(
        chat_id, 
        f"__📝 Branding/Channel Name:__\n\n"
        f"Default: **{mode_name}**\n\n"
        f"• Type your custom name\n"
        f"• Or send **skip** to use default",
        filters=filters.text, 
        timeout=300
    )
    if branding and branding.text.lower() != "skip":
        return branding.text.strip()
    return None

# ==================== ADMIN MANAGEMENT ====================

@app.on_message(filters.command("add_admin") & filters.user(OWNER_ID))
async def add_admin_command(client, message):
    """Add a new admin (Owner only)"""
    try:
        print(f"[ADD_ADMIN] Owner {message.from_user.id} adding admin")
        
        ask_user = await client.ask(
            message.chat.id,
            "👤 **Add New Admin**\n\n"
            "Send the user ID to add as admin\n\n"
            "💡 Get user ID from @userinfobot",
            filters=filters.text,
            timeout=60
        )
        
        if not ask_user:
            return
        
        try:
            new_admin_id = int(ask_user.text.strip())
        except ValueError:
            await message.reply("❌ Invalid user ID. Must be a number.")
            return
        
        if new_admin_id in ADMINS:
            await message.reply(f"ℹ️ User `{new_admin_id}` is already an admin.")
            return
        
        # Add admin
        ADMINS.append(new_admin_id)
        save_admins(ADMINS)
        
        await message.reply(
            f"✅ **Admin Added!**\n\n"
            f"User ID: `{new_admin_id}`\n"
            f"Total admins: {len(ADMINS)}"
        )
        
        print(f"[ADD_ADMIN] ✅ Added {new_admin_id}. Total: {len(ADMINS)}")
        
    except Exception as e:
        print(f"[ADD_ADMIN] ❌ ERROR: {e}")
        await message.reply(f"❌ Error: {type(e).__name__}")

@app.on_message(filters.command("rm_admin") & filters.user(OWNER_ID))
async def remove_admin_command(client, message):
    """Remove an admin (Owner only)"""
    try:
        print(f"[RM_ADMIN] Owner {message.from_user.id} removing admin")
        
        ask_user = await client.ask(
            message.chat.id,
            "🗑️ **Remove Admin**\n\n"
            "Send the user ID to remove from admins",
            filters=filters.text,
            timeout=60
        )
        
        if not ask_user:
            return
        
        try:
            remove_id = int(ask_user.text.strip())
        except ValueError:
            await message.reply("❌ Invalid user ID. Must be a number.")
            return
        
        if remove_id == OWNER_ID:
            await message.reply("❌ Cannot remove the owner!")
            return
        
        if remove_id not in ADMINS:
            await message.reply(f"ℹ️ User `{remove_id}` is not an admin.")
            return
        
        # Remove admin
        ADMINS.remove(remove_id)
        save_admins(ADMINS)
        
        await message.reply(
            f"✅ **Admin Removed!**\n\n"
            f"User ID: `{remove_id}`\n"
            f"Total admins: {len(ADMINS)}"
        )
        
        print(f"[RM_ADMIN] ✅ Removed {remove_id}. Total: {len(ADMINS)}")
        
    except Exception as e:
        print(f"[RM_ADMIN] ❌ ERROR: {e}")
        await message.reply(f"❌ Error: {type(e).__name__}")

@app.on_message(filters.command("list_admins") & filters.user(OWNER_ID))
async def list_admins_command(client, message):
    """List all admins (Owner only)"""
    admin_list = "\n".join([f"• `{admin_id}`" for admin_id in ADMINS])
    await message.reply(
        f"👥 **Admin List**\n\n"
        f"Total: {len(ADMINS)}\n\n"
        f"{admin_list}\n\n"
        f"👑 Owner: `{OWNER_ID}`"
    )

# ==================== USER COMMANDS ====================

@app.on_message(filters.command("start"))
async def start_command(client, message):
    user_id = message.from_user.id
    is_admin = user_id in ADMINS
    is_owner = user_id == OWNER_ID
    print(f"[START] User {user_id} (Admin: {is_admin}, Owner: {is_owner})")
    
    help_text = (
        f"👋 **Welcome {message.from_user.first_name}!**\n\n"
        f"🆔 **Your User ID:** `{user_id}`\n"
        f"👤 **Status:** "
    )
    
    if is_owner:
        help_text += "👑 **Owner**\n\n"
        help_text += (
            f"📝 **Banner Commands:**\n"
            f"• /kdrama - K-Drama banner\n"
            f"• /anime - Anime banner\n"
            f"• /manga - Manga banner\n"
            f"• /m18 - Manhwa18 banner\n"
            f"• /custom - Custom mode banner\n\n"
            f"👑 **Owner Commands:**\n"
            f"• /add_admin - Add new admin\n"
            f"• /rm_admin - Remove admin\n"
            f"• /list_admins - List all admins\n\n"
            f"💡 All modes support custom branding, rating, and chapter/episode!"
        )
    elif is_admin:
        help_text += "✅ **Admin**\n\n"
        help_text += (
            f"📝 **Available Commands:**\n"
            f"• /kdrama - K-Drama banner\n"
            f"• /anime - Anime banner\n"
            f"• /manga - Manga banner\n"
            f"• /m18 - Manhwa18 banner\n"
            f"• /custom - Custom mode banner\n\n"
            f"💡 All modes support custom branding, rating, and chapter/episode!"
        )
    else:
        help_text += "❌ **No Access**\n\n⚠️ You need admin access to use this bot."
    
    await message.reply(help_text)

# ==================== BANNER COMMANDS ====================

@app.on_message(filters.command("kdrama") & filters.user(ADMINS))
async def kdrama_banner_command(client, message): 
    cover = None
    out_path = None
    status = None
    try:
        print(f"[KDRAMA] User {message.from_user.id}")
        
        custom_logo = await ask_branding(client, message.chat.id, "Drama Heaven")
        
        ask_title = await client.ask(message.chat.id, "__🎬 Title:__\n\nExample: *Crash Landing on You*", filters=filters.text, timeout=300)
        if not ask_title:
            return
        title = ask_title.text.strip()
        
        ask_description = await client.ask(message.chat.id, "__📝 Description:__", filters=filters.text, timeout=300)
        if not ask_description:
            return
        description = ask_description.text.strip()
        
        ask_rating = await client.ask(message.chat.id, "__⭐ Rating:__ (skip to skip)", filters=filters.text, timeout=300)
        rating = ask_rating.text.strip() if ask_rating and ask_rating.text.lower() != "skip" else None
        
        ask_chapter = await client.ask(message.chat.id, "__📺 Episode:__ (skip to skip)", filters=filters.text, timeout=300)
        chapter = ask_chapter.text.strip() if ask_chapter and ask_chapter.text.lower() != "skip" else None
        
        ask_cover = await client.ask(message.chat.id, "__🖼️ Cover Image:__", filters=filters.photo | filters.document, timeout=300)
        if not ask_cover:
            return
        
        cover = await ask_cover.download(file_name=f"{message.from_user.id}_kdrama_cover.jpg")
        if not cover:
            await message.reply("❌ Failed to download")
            return
        
        tags = await client.ask(message.chat.id, "__🏷️ Tags:__ (skip to skip)", filters=filters.text, timeout=300)
        tags = tags.text.strip() if tags and tags.text.lower() != "skip" else None
        
        ratio = await client.ask(message.chat.id, "__📐 Ratio:__ (skip for 16:9)", filters=filters.text, timeout=300)
        ratio = ratio.text.strip().lower() if ratio and ratio.text.lower() != "skip" else "16:9"
        
        out_path = f"{message.from_user.id}_kdrama_banner.png"
        status = await message.reply("⏳ Creating...")
        
        render(cover, title, description, out_path, tags=tags, mode="kdrama", logo=custom_logo, ratio=ratio, crop_mode="center", rating=rating, chapter=chapter)
        
        file_size = os.path.getsize(out_path)
        
        if file_size > 10 * 1024 * 1024:
            await client.send_document(message.chat.id, document=out_path, caption="✅")
        else:
            await client.send_photo(message.chat.id, photo=out_path, caption="✅")
        
        await status.delete()
        if os.path.exists(out_path):
            os.remove(out_path)
        if os.path.exists(cover):
            os.remove(cover)
        
        print("[KDRAMA] ✅")
        
    except Exception as e:
        print(f"[KDRAMA] ❌ {e}")
        await message.reply(f"❌ Error")

@app.on_message(filters.command("manga") & filters.user(ADMINS))
async def manga_banner_command(client, message): 
    cover = None
    out_path = None
    status = None
    try:
        print(f"[MANGA] User {message.from_user.id}")
        
        custom_logo = await ask_branding(client, message.chat.id, "MANGA YUGEN")
        ask_title = await client.ask(message.chat.id, "__📚 Title:__", filters=filters.text, timeout=300)
        if not ask_title:
            return
        title = ask_title.text.strip()
        
        ask_description = await client.ask(message.chat.id, "__📝 Description:__", filters=filters.text, timeout=300)
        if not ask_description:
            return
        description = ask_description.text.strip()
        
        ask_rating = await client.ask(message.chat.id, "__⭐ Rating:__ (skip to skip)", filters=filters.text, timeout=300)
        rating = ask_rating.text.strip() if ask_rating and ask_rating.text.lower() != "skip" else None
        
        ask_chapter = await client.ask(message.chat.id, "__📚 Chapter:__ (skip to skip)", filters=filters.text, timeout=300)
        chapter = ask_chapter.text.strip() if ask_chapter and ask_chapter.text.lower() != "skip" else None
        
        ask_cover = await client.ask(message.chat.id, "__🖼️ Cover:__", filters=filters.photo | filters.document, timeout=300)
        if not ask_cover:
            return
        
        cover = await ask_cover.download(file_name=f"{message.from_user.id}_manga_cover.jpg")
        if not cover:
            return
        
        tags = await client.ask(message.chat.id, "__🏷️ Tags:__ (skip to skip)", filters=filters.text, timeout=300)
        tags = tags.text.strip() if tags and tags.text.lower() != "skip" else None
        
        ratio = await client.ask(message.chat.id, "__📐 Ratio:__ (skip for 16:9)", filters=filters.text, timeout=300)
        ratio = ratio.text.strip().lower() if ratio and ratio.text.lower() != "skip" else "16:9"
        
        out_path = f"{message.from_user.id}_manga_banner.png"
        status = await message.reply("⏳ Creating...")
        
        render(cover, title, description, out_path, tags=tags, mode="manga", logo=custom_logo, ratio=ratio, crop_mode="center", rating=rating, chapter=chapter)
        
        file_size = os.path.getsize(out_path)
        if file_size > 10 * 1024 * 1024:
            await client.send_document(message.chat.id, document=out_path, caption="✅")
        else:
            await client.send_photo(message.chat.id, photo=out_path, caption="✅")
        
        await status.delete()
        if os.path.exists(out_path):
            os.remove(out_path)
        if os.path.exists(cover):
            os.remove(cover)
        
        print("[MANGA] ✅")
    except Exception as e:
        print(f"[MANGA] ❌ {e}")

@app.on_message(filters.command("anime") & filters.user(ADMINS))
async def anime_banner_command(client, message): 
    cover = None
    out_path = None
    try:
        print(f"[ANIME] User {message.from_user.id}")
        
        custom_logo = await ask_branding(client, message.chat.id, "ANIME YUGEN")
        ask_title = await client.ask(message.chat.id, "__📺 Title:__", filters=filters.text, timeout=300)
        if not ask_title:
            return
        title = ask_title.text.strip()
        
        ask_description = await client.ask(message.chat.id, "__📝 Description:__", filters=filters.text, timeout=300)
        if not ask_description:
            return
        description = ask_description.text.strip()
        
        ask_rating = await client.ask(message.chat.id, "__⭐ Rating:__ (skip to skip)", filters=filters.text, timeout=300)
        rating = ask_rating.text.strip() if ask_rating and ask_rating.text.lower() != "skip" else None
        
        ask_chapter = await client.ask(message.chat.id, "__📺 Episode:__ (skip to skip)", filters=filters.text, timeout=300)
        chapter = ask_chapter.text.strip() if ask_chapter and ask_chapter.text.lower() != "skip" else None
        
        ask_cover = await client.ask(message.chat.id, "__🖼️ Cover:__", filters=filters.photo | filters.document, timeout=300)
        if not ask_cover:
            return
        
        cover = await ask_cover.download(file_name=f"{message.from_user.id}_anime_cover.jpg")
        tags = await client.ask(message.chat.id, "__🏷️ Tags:__ (skip to skip)", filters=filters.text, timeout=300)
        tags = tags.text.strip() if tags and tags.text.lower() != "skip" else None
        
        ratio = await client.ask(message.chat.id, "__📐 Ratio:__ (skip for 16:9)", filters=filters.text, timeout=300)
        ratio = ratio.text.strip().lower() if ratio and ratio.text.lower() != "skip" else "16:9"
        
        out_path = f"{message.from_user.id}_anime_banner.png"
        status = await message.reply("⏳ Creating...")
        
        render(cover, title, description, out_path, tags=tags, mode="anime", logo=custom_logo, ratio=ratio, crop_mode="center", rating=rating, chapter=chapter)
        
        file_size = os.path.getsize(out_path)
        if file_size > 10 * 1024 * 1024:
            await client.send_document(message.chat.id, document=out_path, caption="✅")
        else:
            await client.send_photo(message.chat.id, photo=out_path, caption="✅")
        
        await status.delete()
        if os.path.exists(out_path):
            os.remove(out_path)
        if os.path.exists(cover):
            os.remove(cover)
        
        print("[ANIME] ✅")
    except Exception as e:
        print(f"[ANIME] ❌ {e}")

@app.on_message(filters.command("m18") & filters.user(ADMINS))
async def m18_banner_command(client, message): 
    cover = None
    out_path = None
    try:
        print(f"[M18] User {message.from_user.id}")
        
        custom_logo = await ask_branding(client, message.chat.id, "Manhwa18cc")
        ask_title = await client.ask(message.chat.id, "__📚 Title:__", filters=filters.text, timeout=300)
        if not ask_title:
            return
        title = ask_title.text.strip()
        
        ask_description = await client.ask(message.chat.id, "__📝 Description:__", filters=filters.text, timeout=300)
        if not ask_description:
            return
        description = ask_description.text.strip()
        
        ask_rating = await client.ask(message.chat.id, "__⭐ Rating:__ (skip to skip)", filters=filters.text, timeout=300)
        rating = ask_rating.text.strip() if ask_rating and ask_rating.text.lower() != "skip" else None
        
        ask_chapter = await client.ask(message.chat.id, "__📚 Chapter:__ (skip to skip)", filters=filters.text, timeout=300)
        chapter = ask_chapter.text.strip() if ask_chapter and ask_chapter.text.lower() != "skip" else None
        
        ask_cover = await client.ask(message.chat.id, "__🖼️ Cover:__", filters=filters.photo | filters.document, timeout=300)
        if not ask_cover:
            return
        
        cover = await ask_cover.download(file_name=f"{message.from_user.id}_m18_cover.jpg")
        tags = await client.ask(message.chat.id, "__🏷️ Tags:__ (skip to skip)", filters=filters.text, timeout=300)
        tags = tags.text.strip() if tags and tags.text.lower() != "skip" else None
        
        ratio = await client.ask(message.chat.id, "__📐 Ratio:__ (skip for 16:9)", filters=filters.text, timeout=300)
        ratio = ratio.text.strip().lower() if ratio and ratio.text.lower() != "skip" else "16:9"
        
        out_path = f"{message.from_user.id}_m18_banner.png"
        status = await message.reply("⏳ Creating...")
        
        render(cover, title, description, out_path, tags=tags, mode="m18", logo=custom_logo, ratio=ratio, crop_mode="center", rating=rating, chapter=chapter)
        
        file_size = os.path.getsize(out_path)
        if file_size > 10 * 1024 * 1024:
            await client.send_document(message.chat.id, document=out_path, caption="✅")
        else:
            await client.send_photo(message.chat.id, photo=out_path, caption="✅")
        
        await status.delete()
        if os.path.exists(out_path):
            os.remove(out_path)
        if os.path.exists(cover):
            os.remove(cover)
        
        print("[M18] ✅")
    except Exception as e:
        print(f"[M18] ❌ {e}")

@app.on_message(filters.command("custom") & filters.user(ADMINS))
async def custom_banner_command(client, message): 
    cover = None
    out_path = None
    status = None
    try:
        print(f"[CUSTOM] User {message.from_user.id}")
        
        # Ask for mode first
        mode_msg = await client.ask(
            message.chat.id,
            "__🎨 Choose Mode:__\n\n"
            "• **manga** - Manga style\n"
            "• **anime** - Anime style\n"
            "• **kdrama** - K-Drama style\n"
            "• **m18** - Manhwa18 style\n\n"
            "Type the mode name:",
            filters=filters.text,
            timeout=300
        )
        
        if not mode_msg or mode_msg.text.lower() not in ["manga", "anime", "kdrama", "m18"]:
            await message.reply("❌ Invalid mode. Use: manga, anime, kdrama, or m18")
            return
        
        mode = mode_msg.text.lower()
        
        # Default names for each mode
        default_names = {
            "manga": "MANGA YUGEN",
            "anime": "ANIME YUGEN",
            "kdrama": "Drama Heaven",
            "m18": "Manhwa18cc"
        }
        
        custom_logo = await ask_branding(client, message.chat.id, default_names[mode])
        
        ask_title = await client.ask(message.chat.id, "__📖 Title:__", filters=filters.text, timeout=300)
        if not ask_title:
            return
        title = ask_title.text.strip()
        
        ask_description = await client.ask(message.chat.id, "__📝 Description:__", filters=filters.text, timeout=300)
        if not ask_description:
            return
        description = ask_description.text.strip()
        
        ask_rating = await client.ask(message.chat.id, "__⭐ Rating:__ (skip to skip)", filters=filters.text, timeout=300)
        rating = ask_rating.text.strip() if ask_rating and ask_rating.text.lower() != "skip" else None
        
        ask_chapter = await client.ask(message.chat.id, "__📚 Chapter/Episode:__ (skip to skip)", filters=filters.text, timeout=300)
        chapter = ask_chapter.text.strip() if ask_chapter and ask_chapter.text.lower() != "skip" else None
        
        ask_cover = await client.ask(message.chat.id, "__🖼️ Cover:__", filters=filters.photo | filters.document, timeout=300)
        if not ask_cover:
            return
        
        cover = await ask_cover.download(file_name=f"{message.from_user.id}_{mode}_cover.jpg")
        if not cover:
            await message.reply("❌ Failed to download")
            return
        
        tags = await client.ask(message.chat.id, "__🏷️ Tags:__ (skip to skip)", filters=filters.text, timeout=300)
        tags = tags.text.strip() if tags and tags.text.lower() != "skip" else None
        
        ratio = await client.ask(message.chat.id, "__📐 Ratio:__ (skip for 16:9)", filters=filters.text, timeout=300)
        ratio = ratio.text.strip().lower() if ratio and ratio.text.lower() != "skip" else "16:9"
        
        out_path = f"{message.from_user.id}_custom_banner.png"
        status = await message.reply("⏳ Creating...")
        
        print(f"[CUSTOM] Rendering {mode} mode...")
        render(cover, title, description, out_path, tags=tags, mode=mode, logo=custom_logo, ratio=ratio, crop_mode="center", rating=rating, chapter=chapter)
        
        file_size = os.path.getsize(out_path)
        
        if file_size > 10 * 1024 * 1024:
            await client.send_document(message.chat.id, document=out_path, caption="✅")
        else:
            await client.send_photo(message.chat.id, photo=out_path, caption="✅")
        
        await status.delete()
        if os.path.exists(out_path):
            os.remove(out_path)
        if os.path.exists(cover):
            os.remove(cover)
        
        print("[CUSTOM] ✅")
        
    except Exception as e:
        print(f"[CUSTOM] ❌ {e}")
        await message.reply(f"❌ Error: {type(e).__name__}")
        if status:
            try:
                await status.delete()
            except:
                pass
        if out_path and os.path.exists(out_path):
            os.remove(out_path)
        if cover and os.path.exists(cover):
            os.remove(cover)

if __name__ == "__main__":
    if not TOKEN or not API_ID or not API_HASH:
        print("❌ Missing credentials")
    else:
        print("🤖 Starting bot...")
        print(f"👑 Owner: {OWNER_ID}")
        print(f"📊 Admins: {len(ADMINS)}")
        print(f"🌐 Flask: http://localhost:{os.environ.get('PORT', 8080)}")
        app.run()
