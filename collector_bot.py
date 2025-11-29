# one_link_gift_bot_fixed_additem.py
# Aiogram v3 compatible (Pydroid3 friendly)
# PUT YOUR TOKEN and ADMIN_ID before running.

import asyncio
import json
import os
from datetime import datetime
from typing import Dict, Any

from aiogram import Bot, Dispatcher
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

# ---------------- CONFIG ----------------
TOKEN = os.getenv("BOT_TOKEN")   # <-- o'zgartiring
ADMIN_ID = os.getenv("ADMIN_ID")           # <-- o'zgartiring
DATA_DIR = "."
USERS_FILE = os.path.join(DATA_DIR, "users.json")
ITEMS_FILE = os.path.join(DATA_DIR, "items.json")
# ----------------------------------------

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ----------------- FS helpers -----------------
def ensure_file(path: str, default):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f, ensure_ascii=False, indent=2)

def load_json(path: str):
    ensure_file(path, {})
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_json(path: str, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# Init files and sample items if needed
ensure_file(USERS_FILE, {})
if not os.path.exists(ITEMS_FILE):
    sample = {
        "akm_redline_lvl2": {"name": "AKM — Redline", "level": 2, "emoji": "🔥"},
        "m4_dragon_lvl3": {"name": "M4A1 — Dragon Flame", "level": 3, "emoji": "🐉"},
        "uc100": {"name": "100 UC Bonus", "level": 1, "emoji": "💎"}
    }
    save_json(ITEMS_FILE, sample)

items: Dict[str, Dict[str, Any]] = load_json(ITEMS_FILE)
users: Dict[str, Dict[str, Any]] = load_json(USERS_FILE)

# ----------------- User helpers -----------------
def ensure_user(uid: int) -> Dict[str, Any]:
    u = users.get(str(uid))
    if not u:
        u = {"inventory": {}, "created_at": datetime.now().isoformat()}
        users[str(uid)] = u
        save_json(USERS_FILE, users)
    return u

def user_has_item(uid: int, item_id: str) -> bool:
    u = users.get(str(uid), {})
    inv = u.get("inventory", {})
    return inv.get(item_id, 0) > 0

def give_item_to_user(uid: int, item_id: str, count: int = 1):
    u = ensure_user(uid)
    inv = u.setdefault("inventory", {})
    inv[item_id] = inv.get(item_id, 0) + count
    save_json(USERS_FILE, users)

def remove_item_from_user(uid: int, item_id: str, count: int = 1) -> bool:
    u = users.get(str(uid))
    if not u:
        return False
    inv = u.get("inventory", {})
    have = inv.get(item_id, 0)
    if have < count:
        return False
    if have == count:
        inv.pop(item_id, None)
    else:
        inv[item_id] = have - count
    save_json(USERS_FILE, users)
    return True

# ---------------- MENU builder ----------------
def menu_keyboard(uid: int):
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    kb.inline_keyboard.append([InlineKeyboardButton(text="📦 Inventar", callback_data="menu_inventory")])
    kb.inline_keyboard.append([InlineKeyboardButton(text="🎁 Hadiya", callback_data="menu_give")])
    if uid == ADMIN_ID:
        kb.inline_keyboard.append([InlineKeyboardButton(text="➕ Add Item (Admin)", callback_data="menu_additem")])
    return kb

# ----------------- Command handlers -----------------
@dp.message(Command("start"))
async def cmd_start(message: Message):
    text = message.text or ""
    parts = text.split(maxsplit=1)
    payload = parts[1].strip() if len(parts) > 1 else ""

    ensure_user(message.from_user.id)

    if not payload:
        # No payload: normal greeting + menu
        await message.reply(
            "👋 Xush kelibsiz! Quyidan menyuni tanlang:",
            reply_markup=menu_keyboard(message.from_user.id)
        )
        return

    item_id = payload.strip()
    # check item exists
    if item_id not in items:
        await message.reply("❌ Bu item topilmadi yoki link noto'g'ri.")
        return

    # check if user already got it
    if user_has_item(message.from_user.id, item_id):
        await message.reply("⛔ Siz bu itemni allaqachon olgansiz.")
        return

    # give item
    give_item_to_user(message.from_user.id, item_id, 1)
    info = items[item_id]
    emoji = info.get("emoji", "")
    await message.reply(f"🎁 Tabriklaymiz! Sizga berildi: {emoji} {info.get('name')} (D{info.get('level')})")

@dp.message(Command("inventory"))
async def cmd_inventory(message: Message):
    u = ensure_user(message.from_user.id)
    inv = u.get("inventory", {})
    if not inv:
        await message.reply("📦 Inventaringiz bo'sh.", reply_markup=menu_keyboard(message.from_user.id))
        return
    lines = ["📦 Sizning inventaringiz:"]
    for iid, cnt in inv.items():
        info = items.get(iid, {"name": iid, "level": "?"})
        emoji = info.get("emoji", "")
        lines.append(f"{emoji} {info.get('name')} (ID: {iid}) — x{cnt} (D{info.get('level','?')})")
    await message.reply("\n".join(lines), reply_markup=menu_keyboard(message.from_user.id))

@dp.message(Command("give"))
async def cmd_give(message: Message):
    text = message.text or ""
    parts = text.split(maxsplit=2)

    # if reply used
    if message.reply_to_message:
        if len(parts) < 2:
            await message.reply("❗ Reply orqali berish uchun: /give <ITEM_ID> (reply to user's message)")
            return
        target_id = message.reply_to_message.from_user.id
        item_id = parts[1].strip()
    else:
        if len(parts) < 3:
            await message.reply("❗ Foydalanish: /give <USER_ID> <ITEM_ID>")
            return
        try:
            target_id = int(parts[1].strip())
        except:
            await message.reply("❗ USER_ID raqam bo'lishi kerak.")
            return
        item_id = parts[2].strip()

    if item_id not in items:
        await message.reply("❌ Bunday ITEM_ID topilmadi.")
        return

    sender_id = message.from_user.id
    if not user_has_item(sender_id, item_id):
        await message.reply("❌ Sizda bu item yo'q yoki zaxirada yo'q.")
        return

    ok = remove_item_from_user(sender_id, item_id, 1)
    if not ok:
        await message.reply("❌ Transferda muammo. Iltimos qayta urinib ko'ring.")
        return
    give_item_to_user(target_id, item_id, 1)

    await message.reply(f"✅ Item '{items[item_id].get('name')}' foydalanuvchi {target_id} ga muvaffaqiyatli yuborildi.", reply_markup=menu_keyboard(sender_id))
    try:
        await bot.send_message(target_id, f"🎁 Sizga sovg'a oldi: {items[item_id].get('emoji','')} {items[item_id].get('name')}")
    except Exception:
        pass

# ----------------- WORKING /additem handler (ADMIN only) -----------------
@dp.message(Command("additem"))
async def cmd_additem(message: Message):
    """
    Admin only: /additem ID|Name|Level|emoji(optional)
    Example:
    /additem sword_oz|O'zlik Qilich|3|⚔️
    """
    if message.from_user.id != ADMIN_ID:
        await message.reply("❌ Bu buyruq faqat admin uchun.", reply_markup=menu_keyboard(message.from_user.id))
        return

    text = message.text or ""
    parts = text.split(maxsplit=1)
    if len(parts) < 2 or "|" not in parts[1]:
        await message.reply("❗ Foydalanish: /additem ID|Name|Level|emoji(optional)\nMasalan:\n/additem akm_red|AKM Red|2|🔥", reply_markup=menu_keyboard(message.from_user.id))
        return

    payload = parts[1].strip()
    pieces = payload.split("|")
    if len(pieces) < 3:
        await message.reply("❗ Kam element. ID|Name|Level kerak.", reply_markup=menu_keyboard(message.from_user.id))
        return

    item_id = pieces[0].strip()
    name = pieces[1].strip()
    try:
        level = int(pieces[2].strip())
    except Exception:
        await message.reply("❗ Level butun son bo'lishi kerak.", reply_markup=menu_keyboard(message.from_user.id))
        return
    emoji = pieces[3].strip() if len(pieces) >= 4 else ""

    # add item and save
    items[item_id] = {"name": name, "level": level, "emoji": emoji}
    save_json(ITEMS_FILE, items)

    # build deep link (use bot username)
    try:
        me = await bot.get_me()
        username = me.username or "your_bot"
    except Exception:
        username = "your_bot"

    deep_link = f"https://t.me/{username}?start={item_id}"
    await message.reply(f"✅ Item qo'shildi: {emoji} {name} (ID: {item_id}, D{level})\nLink (kanalda joylashtiring):\n{deep_link}", reply_markup=menu_keyboard(message.from_user.id))

@dp.message(Command("listitems"))
async def cmd_listitems(message: Message):
    # admin-only listing
    if message.from_user.id != ADMIN_ID:
        await message.reply("❌ Bu buyruq faqat admin uchun.", reply_markup=menu_keyboard(message.from_user.id))
        return
    lines = ["📚 Ro'yxatdagi itemlar:"]
    for iid, info in items.items():
        lines.append(f"{info.get('emoji','')} {info.get('name')} — ID: {iid} (D{info.get('level','?')})")
    await message.reply("\n".join(lines), reply_markup=menu_keyboard(message.from_user.id))

# ----------------- Menu callbacks -----------------
@dp.callback_query(lambda c: c.data == "menu_inventory")
async def cb_inventory(call: CallbackQuery):
    u = ensure_user(call.from_user.id)
    inv = u.get("inventory", {})
    if not inv:
        await call.message.edit_text("📦 Inventaringiz bo'sh.", reply_markup=menu_keyboard(call.from_user.id))
        await call.answer()
        return
    lines = ["📦 Sizning inventaringiz:"]
    for iid, cnt in inv.items():
        info = items.get(iid, {"name": iid, "level": "?"})
        lines.append(f"{info.get('emoji','')} {info.get('name')} — x{cnt} (ID: {iid})")
    await call.message.edit_text("\n".join(lines), reply_markup=menu_keyboard(call.from_user.id))
    await call.answer()

@dp.callback_query(lambda c: c.data == "menu_give")
async def cb_menu_give(call: CallbackQuery):
    await call.message.edit_text("🎁 Item berish:\nFoydalanish:\n/give USER_ID ITEM_ID\nreply → /give ITEM_ID (reply to user)", reply_markup=menu_keyboard(call.from_user.id))
    await call.answer()

@dp.callback_query(lambda c: c.data == "menu_additem")
async def cb_menu_additem(call: CallbackQuery):
    if call.from_user.id != ADMIN_ID:
        await call.answer("Ruxsat yo'q", show_alert=True)
        return
    await call.message.edit_text("➕ Yangi item qo'shish: /additem ID|Name|Level|emoji", reply_markup=menu_keyboard(call.from_user.id))
    await call.answer()

# ----------------- fallback -----------------
@dp.message()
async def fallback(message: Message):
    txt = message.text or ""
    if txt.startswith("/"):
        await message.reply("Noma'lum buyruq. /start — menyu uchun.", reply_markup=menu_keyboard(message.from_user.id))
    else:
        await message.reply("Menyu uchun /start bosing.", reply_markup=menu_keyboard(message.from_user.id))

# ----------------- Run -----------------
async def main():
    print("One-link gift bot ishga tushmoqda...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("Bot to'xtatildi.")
