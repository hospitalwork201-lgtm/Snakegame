import os
import time
import json
import shutil
import random
import threading
from datetime import datetime, timedelta
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import requests

PORT = int(os.getenv("PORT", 9090))
DATA_FILE = "rainbow_db.json"
BACKUP_FILE = "rainbow_db.json.bak"

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://snakegame-a351.onrender.com/index.html")

DB_LOCK = threading.Lock()
SNAKE_ROOMS = {"Easy": None, "Normal": None, "Hard": None}
SNAKE_SESSIONS = {}
TG_USER_STATES = {}

SNAKE_MODES = {
    "Easy": {"fee": 100.0, "kill_reward": 70.0, "admin_cut": 30.0},
    "Normal": {"fee": 500.0, "kill_reward": 350.0, "admin_cut": 150.0},
    "Hard": {"fee": 1000.0, "kill_reward": 700.0, "admin_cut": 300.0}
}

DEFAULT_DB = {
    "config": {
        "tg_channel_url": "https://t.me/RainbowLotteryChannel",
        "tg_support_url": "https://t.me/RainbowSupport247",
        "service_text": "☎️ 24/7 Customer Service\n• Telegram Support: @RainbowSupport247\n• Channel: @RainbowLotteryChannel\n• ငွေသွင်း/ငွေထုတ် အခက်အခဲရှိပါက အချိန်မရွေး ဆက်သွယ်နိုင်ပါသည်။",
        "game_rules": "1. အနည်းဆုံးငွေသွင်း 500 ကျပ်ကနေ သွင်းနိုင်ပါသည်။\n2. ကစားသမားတစ်ယောက်အား ဂိမ်းအကောင့်တစ်ခုသာ ရှိရပါမည်။\n3. ဂိမ်းအကောင့်နှင့် ဂိမ်းရလာဒ်တွေအကုန်သည် တစ်ရက်တည်းသာ အကျိုးဝင်ပါမည်။ ထို့ကြောင့် ည 11 နာရီဆိုလျှင် အကောင့်ထဲတွင်ရှိသမျှ အားလုံးကို ပြန်လည်ထုတ်ပေးမည်ဖြစ်ပါသည်။\n4. မသမာသောနည်းလမ်းဖြင့် ဆော့ကစားသူများကို ထုတ်ပေးမည်မဟုတ်ပါ။",
        "min_deposit_amt": 500,
        "min_withdraw_amt": 500,
        "daily_withdraw_limit": 5,
        "agent_comm_pct": 0.6,
        "snake_max_players": 20,
        "snake_bot_count": 5,
        "snake_kill_limit": 15,
        "snake_duration_sec": 300,
        "checkin_rewards": [100, 200, 300, 500, 800, 1200, 2500],
        "wheel_prizes": [0, 100, 200, 500, 1000, 2000],
        "maintenance_mode": False,
        "enable_snake": True,
        "enable_gogo": True,
        "auto_cashout_2300": True
    },
    "payment_accounts": [
        {"id": 1, "method": "KBZPAY", "number": "09777888999", "name": "U Kyaw"},
        {"id": 2, "method": "KBZPAY", "number": "09777111222", "name": "Daw Hla"},
        {"id": 3, "method": "WAVEPAY", "number": "09444555666", "name": "Daw Mya"},
        {"id": 4, "method": "WAVEPAY", "number": "09444333222", "name": "U Ba"}
    ],
    "gift_codes": [
        {"code": "RAINBOW500", "mode": "fixed", "amount": 500, "total_pool": 50000, "max_claims": 100, "claimed_by": []}
    ],
    "admins": [
        {
            "username": "admin",
            "password": "admin123",
            "role": "master",
            "label": "Master Owner",
            "perms": ["finance", "result", "broadcast", "users", "settings", "subadmins"]
        }
    ],
    "nightly_batches": [],
    "audit_logs": [],
    "forced_gogo": None,
    "settled_periods": {},
    "gogo_history": [],
    "snake_matches": [],
    "broadcasts": [
        {
            "id": 1,
            "target_uid": "ALL",
            "title": "🐍 Worms Zone 5D Landscape & 🎯 Go Go Live!",
            "text": "အနည်းဆုံး 500 ကျပ်မှ စတင်ငွေသွင်းပြီး Snake Arena နှင့် Go Go ဂိမ်းများ ကစားနိုင်ပါပြီ။ ည 11 နာရီတိုင်း Balance အားလုံး Auto Cashout ထုတ်ပေးပြီး 0 ပြန်စပါသည်။",
            "time": "2026-12-13 02:00:00"
        }
    ],
    "users": [
        {
            "uid": "000001",
            "tg_id": "",
            "tg_username": "@master",
            "tg_name": "Master Player",
            "phone": "09000000001",
            "nickname": "Player 000001",
            "avatar": "🐍",
            "language": "my",
            "password": "admin123",
            "invitedBy": "SYSTEM",
            "balance": 10000.0,
            "commissionBalance": 0.0,
            "totalBonusEarned": 0.0,
            "vip": 0,
            "exp": 0.0,
            "totalDeposit": 0.0,
            "checkinStreak": 0,
            "lastCheckin": "",
            "lastWheelSpin": "",
            "boundPayment": {"kpay_phone": "", "kpay_name": "", "wave_phone": "", "wave_name": "", "locked": False},
            "bonusHistory": [],
            "banned": False,
            "outcomeControl": "normal",
            "lastIp": "127.0.0.1",
            "createdAt": "2026-12-13 00:00:00"
        }
    ],
    "finance": [],
    "bets": []
}

def get_current_period() -> str:
    now = datetime.now()
    minute_of_day = now.hour * 60 + now.minute + 1
    return f"{now.strftime('%Y%m%d')}{minute_of_day:04d}"

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def today_str():
    return datetime.now().strftime("%Y-%m-%d")

def yesterday_str():
    return (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

def save_db(data):
    tmp_file = DATA_FILE + ".tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_file, DATA_FILE)
    try:
        shutil.copy2(DATA_FILE, BACKUP_FILE)
    except Exception:
        pass

def load_db():
    for path in (DATA_FILE, BACKUP_FILE):
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for k, v in DEFAULT_DB.items():
                        if k not in data:
                            data[k] = v
                    for ck, cv in DEFAULT_DB["config"].items():
                        if ck not in data["config"]:
                            data["config"][ck] = cv
                    return data
            except Exception:
                continue
    save_db(DEFAULT_DB)
    return json.loads(json.dumps(DEFAULT_DB))

DB = load_db()

def add_audit(admin_user: str, action: str):
    DB["audit_logs"].insert(0, {"time": now_str(), "admin": admin_user, "action": action})
    DB["audit_logs"] = DB["audit_logs"][:300]

def credit_bonus(u: dict, amt: float, source: str, note: str = ""):
    u["balance"] = round(float(u["balance"]) + amt, 2)
    u["totalBonusEarned"] = round(float(u.get("totalBonusEarned", 0.0)) + amt, 2)
    u.setdefault("bonusHistory", []).insert(0, {
        "id": f"BN{int(time.time()*1000)}",
        "source": source,
        "amount": round(amt, 2),
        "note": note,
        "time": now_str()
    })
    u["bonusHistory"] = u["bonusHistory"][:100]

# ================= NIGHTLY ZERO-RESET CASHOUT ENGINE =================
def execute_nightly_zero_reset(actor: str = "SYSTEM_11PM", include_master: bool = False) -> dict:
    batch_id = f"NIGHT_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    payout_items = []
    total_paid = 0.0

    for u in DB["users"]:
        if not include_master and u["uid"] == "000001":
            continue
        bal = round(float(u.get("balance", 0.0)), 2)
        if bal > 0:
            bp = u.get("boundPayment") or {}
            method = "KBZPAY" if bp.get("kpay_phone") else ("WAVEPAY" if bp.get("wave_phone") else "UNBOUND")
            acc_phone = bp.get("kpay_phone") or bp.get("wave_phone") or u.get("phone", "-")
            acc_name = bp.get("kpay_name") or bp.get("wave_name") or u.get("nickname", "-")
            acc_info = f"{acc_phone} ({acc_name})"

            # Reset user balance to 0.00
            u["balance"] = 0.0
            total_paid = round(total_paid + bal, 2)

            tx_id = f"WD23_{u['uid']}_{int(time.time())}"
            DB["finance"].insert(0, {
                "id": tx_id,
                "type": "Withdraw",
                "uid": u["uid"],
                "user": f"ID:{u['uid']}",
                "method": method,
                "ref": f"Nightly Zero-Reset -> {acc_info}",
                "amount": bal,
                "youGet": bal,
                "status": "Approved",
                "remarks": f"ညအချိန် ငွေပြန်လွှဲပြီး Balance 0 ပြန်စခြင်း ({batch_id})",
                "time": now_str()
            })

            payout_items.append({
                "uid": u["uid"],
                "nickname": u.get("nickname", ""),
                "method": method,
                "account": acc_info,
                "amount": bal
            })

            if u.get("tg_id"):
                send_tg_message(
                    u["tg_id"],
                    f"🌙 <b>ညအချိန် ငွေစာရင်းရှင်းလင်းခြင်း ပြီးစီးပါပြီ</b>\n"
                    f"• လွှဲပေးငွေ: <b>K{bal:,.2f}</b>\n"
                    f"• လက်ခံအကောင့်: <b>{method}</b> — <code>{acc_info}</code>\n"
                    f"• လက်ရှိ Balance: <b>K0.00</b> (မနက်ဖြန်အတွက် အသစ်ပြန်စပါမည်)"
                )

    batch_record = {
        "batch_id": batch_id,
        "time": now_str(),
        "actor": actor,
        "player_count": len(payout_items),
        "total_amount": total_paid,
        "items": payout_items
    }
    DB.setdefault("nightly_batches", []).insert(0, batch_record)
    DB["nightly_batches"] = DB["nightly_batches"][:60]
    add_audit(actor, f"Nightly Zero-Reset: {len(payout_items)} players, Total K{total_paid:,.2f}")
    save_db(DB)
    return batch_record

def get_or_create_tg_user(tg_id: str, tg_username: str, tg_name: str, inv_code: str = "000001") -> dict:
    tg_id = str(tg_id)
    u = next((x for x in DB["users"] if str(x.get("tg_id")) == tg_id), None)
    if u:
        if tg_username:
            u["tg_username"] = tg_username if tg_username.startswith("@") else f"@{tg_username}"
        if tg_name:
            u["tg_name"] = tg_name
        return u

    nxt = len(DB["users"]) + 1
    uid = f"{nxt:06d}"
    while any(x["uid"] == uid for x in DB["users"]):
        nxt += 1
        uid = f"{nxt:06d}"

    uname = (tg_username if tg_username.startswith("@") else f"@{tg_username}") if tg_username else "NoUsername"
    new_u = {
        "uid": uid, "tg_id": tg_id, "tg_username": uname, "tg_name": tg_name or f"Player {uid}",
        "phone": f"TG_{tg_id}", "nickname": tg_name or f"Player {uid}", "avatar": "🐍", "language": "my",
        "password": str(random.randint(100000, 999999)), "invitedBy": inv_code or "000001",
        "balance": 0.0, "commissionBalance": 0.0, "totalBonusEarned": 0.0,
        "vip": 0, "exp": 0.0, "totalDeposit": 0.0,
        "checkinStreak": 0, "lastCheckin": "", "lastWheelSpin": "",
        "boundPayment": {"kpay_phone": "", "kpay_name": "", "wave_phone": "", "wave_name": "", "locked": False},
        "bonusHistory": [], "banned": False, "outcomeControl": "normal", "lastIp": "Telegram", "createdAt": now_str()
    }
    DB["users"].append(new_u)
    save_db(DB)
    return new_u

def build_player_report(uid: str, date_filter: str = "", month_filter: str = "") -> dict:
    u = next((x for x in DB["users"] if str(x["uid"]) == str(uid)), None)
    if not u:
        return {}
    prefix = date_filter.strip() if date_filter.strip() else month_filter.strip()
    match_t = lambda t: True if not prefix else str(t or "").startswith(prefix)

    fin_list = [f for f in DB["finance"] if str(f["uid"]) == str(uid) and match_t(f.get("time"))]
    bet_list = [b for b in DB["bets"] if str(b["uid"]) == str(uid) and match_t(b.get("time"))]
    snk_list = [m for m in DB.get("snake_matches", []) if str(m["uid"]) == str(uid) and match_t(m.get("time"))]
    bon_list = [bn for bn in u.get("bonusHistory", []) if match_t(bn.get("time"))]

    dep_sum = sum(float(f["amount"]) for f in fin_list if f["type"] == "Deposit" and f["status"] == "Approved")
    wd_sum = sum(float(f["amount"]) for f in fin_list if f["type"] == "Withdraw" and f["status"] == "Approved")
    gogo_bet = sum(float(b["amount"]) for b in bet_list)
    gogo_win = sum(float(b.get("payout", 0)) for b in bet_list if b.get("status") == "Win")
    snk_fee = sum(float(m["fee"]) for m in snk_list)
    snk_win = sum(float(m.get("payout", 0)) for m in snk_list)
    bon_sum = sum(float(bn.get("amount", 0)) for bn in bon_list)

    return {
        "uid": u["uid"], "nickname": u.get("nickname", ""), "balance": u["balance"],
        "boundPayment": u.get("boundPayment", {}), "filter": prefix or "ALL TIME",
        "summary": {
            "deposit": round(dep_sum, 2), "withdraw": round(wd_sum, 2),
            "totalBet": round(gogo_bet + snk_fee, 2), "totalWin": round(gogo_win + snk_win, 2),
            "netPlayerPnL": round((gogo_win + snk_win) - (gogo_bet + snk_fee), 2),
            "totalBonus": round(bon_sum, 2)
        }
    }

# ================= TELEGRAM BOT & MENU BUTTON ("Play") =================
def send_tg_message(chat_id, text, reply_markup=None):
    if not BOT_TOKEN or not chat_id:
        return
    try:
        payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
        if reply_markup:
            payload["reply_markup"] = reply_markup
        requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json=payload, timeout=8)
    except Exception:
        pass

def configure_bot_menu_button():
    if not BOT_TOKEN or not WEBAPP_URL.startswith("https://"):
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{BOT_TOKEN}/setChatMenuButton",
            json={"menu_button": {"type": "web_app", "text": "Play", "web_app": {"url": WEBAPP_URL}}},
            timeout=8
        )
    except Exception:
        pass

def get_main_reply_kb():
    return {
        "keyboard": [
            [{"text": "👤 Account"}, {"text": "🎮 Play"}],
            [{"text": "📜 ဂိမ်းစည်းမျဉ်း"}, {"text": "☎️ Service"}]
        ],
        "resize_keyboard": True
    }

def get_account_reply_kb():
    return {
        "keyboard": [
            [{"text": "🎮 Play"}, {"text": "🏦 Bind KPay/Wave"}],
            [{"text": "💳 Deposit"}, {"text": "🏧 Withdraw"}],
            [{"text": "🔙 Back"}]
        ],
        "resize_keyboard": True
    }

def get_play_inline_kb(uid: str):
    sep = "&" if "?" in WEBAPP_URL else "?"
    url = f"{WEBAPP_URL}{sep}uid={uid}"
    if url.startswith("https://"):
        return {
            "inline_keyboard": [
                [{"text": "🌈 Play", "web_app": {"url": url}}],
                [{"text": "📢 Signal Channel", "url": DB["config"].get("tg_channel_url", "https://t.me/RainbowLotteryChannel")}]
            ]
        }
    return None

def telegram_bot_polling():
    if not BOT_TOKEN:
        return
    configure_bot_menu_button()
    offset = 0
    last_cashout_date = ""

    while True:
        now = datetime.now()
        if now.hour == 23 and now.minute == 0 and last_cashout_date != today_str():
            last_cashout_date = today_str()
            with DB_LOCK:
                if DB["config"].get("auto_cashout_2300", True):
                    execute_nightly_zero_reset("SYSTEM_11PM", False)

        try:
            r = requests.get(f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates", params={"offset": offset, "timeout": 15}, timeout=20).json()
            for upd in r.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or {}
                chat_id = str((msg.get("chat") or {}).get("id", ""))
                frm = msg.get("from") or {}
                tg_id = str(frm.get("id", chat_id))
                tg_uname = frm.get("username", "")
                tg_name = f"{frm.get('first_name', '')} {frm.get('last_name', '')}".strip() or "Player"
                text = (msg.get("text") or "").strip()
                photos = msg.get("photo") or []
                caption = (msg.get("caption") or "").strip()

                if not chat_id:
                    continue

                with DB_LOCK:
                    u = get_or_create_tg_user(tg_id, tg_uname, tg_name)
                    rules_txt = DB["config"].get("game_rules", "")
                    service_txt = DB["config"].get("service_text", "")

                if text.startswith("/start"):
                    TG_USER_STATES.pop(tg_id, None)
                    welcome = (
                        f"🌈 <b>မင်္ဂလာပါ {u['tg_name']}!</b>\n\n"
                        f"👤 <b>Profile:</b> {u['tg_name']}\n"
                        f"🔗 <b>Username:</b> {u['tg_username']}\n"
                        f"🆔 <b>Telegram ID:</b> <code>{tg_id}</code>\n"
                        f"🎮 <b>Game ID:</b> <code>{u['uid']}</code>\n"
                        f"💰 <b>Balance:</b> <b>K{u['balance']:,.2f}</b>\n\n"
                        f"👇 အောက်ပါ <b>Play</b> ခလုတ်ကို နှိပ်ပြီး ဂိမ်းထဲ တိုက်ရိုက်ဝင်ရောက်နိုင်ပါသည်။"
                    )
                    send_tg_message(chat_id, welcome, get_main_reply_kb())
                    ikb = get_play_inline_kb(u["uid"])
                    if ikb:
                        send_tg_message(chat_id, "🎮 <b>Worms Zone 5D & Go Go Game:</b>", ikb)
                    continue

                if text == "👤 Account":
                    TG_USER_STATES.pop(tg_id, None)
                    bp = u.get("boundPayment") or {}
                    bp_str = "🔒 မှတ်ပုံတင်ပြီး" if bp.get("locked") else "⚠️ မမှတ်ပုံတင်ရသေးပါ"
                    acc_msg = (
                        f"👤 <b>ACCOUNT INFORMATION</b>\n"
                        f"━━━━━━━━━━━━━━━━━━\n"
                        f"• <b>Telegram Profile:</b> {u['tg_name']}\n"
                        f"• <b>Username:</b> {u['tg_username']}\n"
                        f"• <b>Telegram ID:</b> <code>{tg_id}</code>\n"
                        f"• <b>Game ID:</b> <code>{u['uid']}</code>\n"
                        f"• <b>Balance:</b> <b>K{u['balance']:,.2f}</b>\n"
                        f"• <b>Payment Account:</b> {bp_str}"
                    )
                    send_tg_message(chat_id, acc_msg, get_account_reply_kb())

                elif text == "🎮 Play":
                    ikb = get_play_inline_kb(u["uid"])
                    send_tg_message(chat_id, f"🎮 <b>Game ID:</b> <code>{u['uid']}</code> | <b>Balance:</b> K{u['balance']:,.2f}\n👇 အောက်ပါ <b>Play</b> ခလုတ်ကို နှိပ်ပါ:", ikb or get_main_reply_kb())

                elif text == "📜 ဂိမ်းစည်းမျဉ်း":
                    send_tg_message(chat_id, f"📜 <b>ဂိမ်းစည်းမျဉ်းများ</b>\n\n{rules_txt}", get_main_reply_kb())

                elif text == "☎️ Service":
                    send_tg_message(chat_id, service_txt, get_main_reply_kb())

                elif text == "🔙 Back":
                    TG_USER_STATES.pop(tg_id, None)
                    send_tg_message(chat_id, "🏠 ပင်မမီနူးသို့ ပြန်ရောက်ပါပြီ။", get_main_reply_kb())

                elif text == "🏦 Bind KPay/Wave":
                    bp = u.get("boundPayment") or {}
                    if bp.get("locked"):
                        send_tg_message(chat_id, f"🔒 <b>မှတ်ပုံတင်ပြီးသားဖြစ်ပါသည်</b> (Admin မှသာ ပြင်ဆင်နိုင်ပါသည်)\n• KPay: {bp.get('kpay_phone') or '-'} ({bp.get('kpay_name') or '-'})\n• Wave: {bp.get('wave_phone') or '-'} ({bp.get('wave_name') or '-'})", get_account_reply_kb())
                    else:
                        TG_USER_STATES[tg_id] = {"step": "bind_pay"}
                        send_tg_message(chat_id, "🏦 <b>KBZPay သို့မဟုတ် WavePay မှတ်ပုံတင်ရန်</b>\n⚠️ တစ်ကြိမ်တင်ပြီးပါက ပြန်ပြင်ခွင့်မရှိပါ။\n\nပုံစံအတိုင်း ပို့ပေးပါ:\n<code>KBZPAY 09777888999 U Kyaw</code>\n(သို့မဟုတ်)\n<code>WAVEPAY 09444555666 Daw Mya</code>", get_account_reply_kb())

                elif text == "💳 Deposit":
                    bp = u.get("boundPayment") or {}
                    if not bp.get("locked"):
                        send_tg_message(chat_id, "⚠️ ငွေသွင်း/ငွေထုတ် မလုပ်မီ <b>🏦 Bind KPay/Wave</b> ခလုတ်ကိုနှိပ်ပြီး အရင်မှတ်ပုံတင်ပါ!", get_account_reply_kb())
                    else:
                        TG_USER_STATES[tg_id] = {"step": "dep_choose_method"}
                        kb = {"keyboard": [[{"text": "🔵 KBZPay ဖြင့်သွင်းမည်"}, {"text": "🟡 WavePay ဖြင့်သွင်းမည်"}], [{"text": "🔙 Back"}]], "resize_keyboard": True}
                        send_tg_message(chat_id, "💳 <b>မည်သည့်စနစ်ဖြင့် ငွေသွင်းမည်နည်း?</b>\nKBZPay သို့မဟုတ် WavePay ရွေးချယ်ပါ:", kb)

                elif text in ("🔵 KBZPay ဖြင့်သွင်းမည်", "🟡 WavePay ဖြင့်သွင်းမည်"):
                    method = "KBZPAY" if "KBZPay" in text else "WAVEPAY"
                    bp = u.get("boundPayment") or {}
                    if method == "KBZPAY" and not bp.get("kpay_phone"):
                        send_tg_message(chat_id, "❌ သင့်အကောင့်တွင် KBZPay မှတ်ပုံတင်ထားခြင်း မရှိပါ!", get_account_reply_kb())
                        continue
                    if method == "WAVEPAY" and not bp.get("wave_phone"):
                        send_tg_message(chat_id, "❌ သင့်အကောင့်တွင် WavePay မှတ်ပုံတင်ထားခြင်း မရှိပါ!", get_account_reply_kb())
                        continue
                    with DB_LOCK:
                        accs = [a for a in DB.get("payment_accounts", []) if a["method"] == method]
                    if not accs:
                        send_tg_message(chat_id, f"❌ {method} Admin အကောင့် မရှိသေးပါ", get_account_reply_kb())
                        continue
                    chosen = random.choice(accs)
                    TG_USER_STATES[tg_id] = {"step": "dep_wait_receipt", "method": method, "receiver": f"{chosen['number']} ({chosen['name']})"}
                    send_tg_message(
                        chat_id,
                        f"💳 <b>{method} ငွေသွင်းရန် (အနည်းဆုံး 500 ကျပ်)</b>\n\n"
                        f"ငွေလွှဲရမည့် Admin အကောင့် (ကျပန်းအလှည့်ကျ):\n"
                        f"📞 <code>{chosen['number']}</code> ({chosen['name']})\n\n"
                        f"ငွေလွှဲပြီးပါက <b>ပြေစာဓာတ်ပုံ (သို့) စာသား</b> ကို အောက်ပါပုံစံအတိုင်း ပို့ပေးပါ:\n"
                        f"<code>5000 123456</code>",
                        get_account_reply_kb()
                    )

                elif text == "🏧 Withdraw":
                    bp = u.get("boundPayment") or {}
                    if not bp.get("locked"):
                        send_tg_message(chat_id, "⚠️ <b>🏦 Bind KPay/Wave</b> တွင် အကောင့်အရင်မှတ်ပုံတင်ပါ!", get_account_reply_kb())
                    else:
                        TG_USER_STATES[tg_id] = {"step": "wd_input"}
                        send_tg_message(chat_id, f"🏧 <b>ငွေထုတ်ရန်</b> (လက်ကျန်ငွေ: <b>K{u['balance']:,.2f}</b>)\n\nထုတ်ယူလိုသော ပမာဏကို ရိုက်ထည့်ပါ (ဥပမာ: <code>5000</code>):", get_account_reply_kb())

                elif tg_id in TG_USER_STATES:
                    st_obj = TG_USER_STATES[tg_id]
                    st = st_obj.get("step")
                    raw_in = caption if photos else text

                    if st == "bind_pay":
                        parts = raw_in.split()
                        if len(parts) >= 3 and parts[0].upper() in ("KBZPAY", "WAVEPAY"):
                            m, ph, nm = parts[0].upper(), parts[1], " ".join(parts[2:])
                            with DB_LOCK:
                                u_obj = next((x for x in DB["users"] if str(x.get("tg_id")) == tg_id), None)
                                if u_obj:
                                    bp = u_obj.setdefault("boundPayment", {})
                                    if m == "KBZPAY": bp["kpay_phone"], bp["kpay_name"] = ph, nm
                                    else: bp["wave_phone"], bp["wave_name"] = ph, nm
                                    bp["locked"] = True
                                    save_db(DB)
                            TG_USER_STATES.pop(tg_id, None)
                            send_tg_message(chat_id, f"✅ <b>{m}</b> ({ph} - {nm}) ကို အောင်မြင်စွာ မှတ်ပုံတင်ပြီးပါပြီ!", get_account_reply_kb())
                        else:
                            send_tg_message(chat_id, "⚠️ ပုံစံမှန်ကန်စွာ ပို့ပေးပါ (ဥပမာ: <code>KBZPAY 09777888999 U Kyaw</code>)")

                    elif st == "dep_wait_receipt":
                        parts = raw_in.split()
                        if len(parts) >= 2 and parts[0].isdigit():
                            amt = float(parts[0])
                            tx_digits = parts[1]
                            method, rec_info = st_obj["method"], st_obj["receiver"]
                            with DB_LOCK:
                                u_obj = next((x for x in DB["users"] if str(x.get("tg_id")) == tg_id), None)
                                bp = u_obj.get("boundPayment") or {}
                                bound_desc = f"KBZPay: {bp.get('kpay_phone')} ({bp.get('kpay_name')})" if method == "KBZPAY" else f"WavePay: {bp.get('wave_phone')} ({bp.get('wave_name')})"
                                if amt >= 500 and u_obj:
                                    tx_id = f"TGD{int(time.time())}"
                                    DB["finance"].insert(0, {
                                        "id": tx_id, "type": "Deposit", "uid": u_obj["uid"], "user": f"ID:{u_obj['uid']}",
                                        "method": method, "txId": tx_digits,
                                        "ref": f"TX:{tx_digits} | From: {bound_desc} -> {rec_info}" + (" [Photo Slip]" if photos else ""),
                                        "amount": amt, "youGet": amt, "status": "Pending", "time": now_str()
                                    })
                                    save_db(DB)
                                    TG_USER_STATES.pop(tg_id, None)
                                    send_tg_message(chat_id, f"✅ ငွေသွင်းစာရင်း <b>K{amt:,.0f}</b> ({tx_id}) တင်သွင်းပြီးပါပြီ။", get_account_reply_kb())
                                    send_tg_message(ADMIN_CHAT_ID, f"🔔 <b>TG Deposit:</b> ID <code>{u_obj['uid']}</code> | {method} | <b>K{amt:,.0f}</b> | TX: {tx_digits}")
                                else:
                                    send_tg_message(chat_id, "❌ အနည်းဆုံး 500 ကျပ် သွင်းရပါမည်။")
                        else:
                            send_tg_message(chat_id, "⚠️ ပမာဏနှင့် Transaction ID ထည့်ပေးပါ (ဥပမာ: <code>5000 123456</code>)")

                    elif st == "wd_input":
                        if raw_in.isdigit():
                            amt = float(raw_in)
                            with DB_LOCK:
                                u_obj = next((x for x in DB["users"] if str(x.get("tg_id")) == tg_id), None)
                                bp = u_obj.get("boundPayment") or {}
                                method = "KBZPAY" if bp.get("kpay_phone") else "WAVEPAY"
                                bound_desc = f"KBZPay: {bp.get('kpay_phone')} ({bp.get('kpay_name')})" if method == "KBZPAY" else f"WavePay: {bp.get('wave_phone')} ({bp.get('wave_name')})"
                                if amt >= 500 and u_obj and float(u_obj["balance"]) >= amt:
                                    u_obj["balance"] = round(float(u_obj["balance"]) - amt, 2)
                                    tx_id = f"TGW{int(time.time())}"
                                    DB["finance"].insert(0, {
                                        "id": tx_id, "type": "Withdraw", "uid": u_obj["uid"], "user": f"ID:{u_obj['uid']}",
                                        "method": method, "ref": bound_desc, "amount": amt, "youGet": amt, "status": "Pending", "time": now_str()
                                    })
                                    save_db(DB)
                                    TG_USER_STATES.pop(tg_id, None)
                                    send_tg_message(chat_id, f"✅ ငွေထုတ်စာရင်း <b>K{amt:,.0f}</b> ({tx_id}) တင်သွင်းပြီးပါပြီ။", get_account_reply_kb())
                                    send_tg_message(ADMIN_CHAT_ID, f"🔔 <b>TG Withdraw:</b> ID <code>{u_obj['uid']}</code> | <b>K{amt:,.0f}</b> | {bound_desc}")
                                else:
                                    send_tg_message(chat_id, "❌ အနည်းဆုံး 500 ကျပ် (သို့) လက်ကျန်ငွေ မလုံလောက်ပါ။")
        except Exception:
            time.sleep(4)

# ================= 1-MIN GO GO SMART AUTO ENGINE =================
def calc_gogo_payout(pick: str, amount: float, win_num: int) -> float:
    is_big = win_num >= 5
    is_green = win_num in (1, 3, 5, 7, 9)
    is_red = win_num in (0, 2, 4, 6, 8)
    is_violet = win_num in (0, 5)
    mult = 0.0
    if pick == "Big" and is_big: mult = 1.96
    elif pick == "Small" and not is_big: mult = 1.96
    elif pick == "Green" and is_green: mult = 1.5 if win_num == 5 else 1.96
    elif pick == "Red" and is_red: mult = 1.5 if win_num == 0 else 1.96
    elif pick == "Violet" and is_violet: mult = 4.5
    elif pick == f"Number {win_num}": mult = 9.0
    return round(amount * mult, 2)

def choose_smart_gogo(period: str) -> int:
    pb = [b for b in DB["bets"] if b.get("game") == "gogo" and str(b.get("period")) == str(period) and b.get("status") == "Pending"]
    if not pb:
        return random.randint(0, 9)
    for b in pb:
        u = next((x for x in DB["users"] if str(x["uid"]) == str(b["uid"])), None)
        if u and u.get("outcomeControl") == "force_win":
            w = [n for n in range(10) if calc_gogo_payout(b["pick"], float(b["amount"]), n) > 0]
            if w: return random.choice(w)
        elif u and u.get("outcomeControl") == "force_lose":
            l = [n for n in range(10) if calc_gogo_payout(b["pick"], float(b["amount"]), n) == 0]
            if l: return random.choice(l)

    payouts = {n: sum(calc_gogo_payout(b["pick"], float(b["amount"]), n) for b in pb) for n in range(10)}
    min_payout = min(payouts.values())
    lowest_nums = [n for n, out in payouts.items() if out == min_payout]
    return random.choice(lowest_nums)

def settle_gogo_period(period: str):
    key = f"gogo:{period}"
    if key in DB["settled_periods"]:
        return
    DB["settled_periods"][key] = True

    if DB.get("forced_gogo") is not None:
        win_num = int(DB["forced_gogo"])
        DB["forced_gogo"] = None
    else:
        win_num = choose_smart_gogo(period)

    for b in DB["bets"]:
        if b.get("game") == "gogo" and str(b.get("period")) == str(period) and b.get("status") == "Pending":
            pay = calc_gogo_payout(b["pick"], float(b["amount"]), win_num)
            b["status"] = "Win" if pay > 0 else "Lose"
            b["payout"] = pay
            if pay > 0:
                u = next((x for x in DB["users"] if str(x["uid"]) == str(b["uid"])), None)
                if u:
                    u["balance"] = round(float(u["balance"]) + pay, 2)

    if not any(h["period"] == period for h in DB["gogo_history"]):
        DB["gogo_history"].insert(0, {"period": period, "num": win_num})
        DB["gogo_history"] = DB["gogo_history"][:200]
    save_db(DB)

def gogo_worker():
    last_p = get_current_period()
    while True:
        try:
            cur_p = get_current_period()
            with DB_LOCK:
                stale = {str(b["period"]) for b in DB["bets"] if b.get("game") == "gogo" and b.get("status") == "Pending" and str(b["period"]) != cur_p}
                if cur_p != last_p:
                    stale.add(last_p)
                    last_p = cur_p
                for sp in sorted(stale):
                    settle_gogo_period(sp)
        except Exception:
            pass
        time.sleep(0.5)

# ================= HTTP API HANDLER =================
class RainbowHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_json(self, obj, code=200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path == "/":
            self.path = "/index.html"
            return super().do_GET()

        if path == "/api/sync":
            uid = (qs.get("uid") or [""])[0]
            cur_p = get_current_period()
            sec_rem = 59 - datetime.now().second
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == str(uid)), None) if uid else None
                user_payload = None
                if u:
                    lc = u.get("lastCheckin", "")
                    if lc and lc not in (today_str(), yesterday_str()):
                        u["checkinStreak"] = 0
                    user_payload = {
                        "uid": u["uid"], "tg_id": u.get("tg_id", ""), "tg_username": u.get("tg_username", ""),
                        "tg_name": u.get("tg_name", ""), "phone": u["phone"],
                        "nickname": u.get("nickname", f"Player {u['uid']}"), "avatar": u.get("avatar", "🐍"),
                        "language": u.get("language", "my"), "balance": u["balance"],
                        "checkinStreak": int(u.get("checkinStreak", 0)),
                        "checkedInToday": u.get("lastCheckin") == today_str(),
                        "spunToday": u.get("lastWheelSpin") == today_str(),
                        "boundPayment": u.get("boundPayment", {"kpay_phone": "", "kpay_name": "", "wave_phone": "", "wave_name": "", "locked": False}),
                        "bonusHistory": u.get("bonusHistory", [])[:50],
                        "deposits": [f for f in DB["finance"] if str(f["uid"]) == str(uid) and f["type"] == "Deposit"][:25],
                        "withdrawals": [f for f in DB["finance"] if str(f["uid"]) == str(uid) and f["type"] == "Withdraw"][:25],
                        "myBets": [b for b in DB["bets"] if str(b["uid"]) == str(uid)][:60],
                        "snakeMatches": [m for m in DB.get("snake_matches", []) if str(m["uid"]) == str(uid)][:30]
                    }

                self.send_json({
                    "config": DB["config"],
                    "broadcasts": DB["broadcasts"][:15],
                    "round": {"period": cur_p, "timeRemaining": sec_rem, "gogoHistory": DB.get("gogo_history", [])[:100]},
                    "user": user_payload
                })
            return

        if path == "/api/random_receiver":
            method = (qs.get("method") or ["KBZPAY"])[0].upper()
            with DB_LOCK:
                accs = [a for a in DB.get("payment_accounts", []) if str(a.get("method", "")).upper() == method]
                if not accs:
                    return self.send_json({"ok": False, "error": f"{method} အကောင့် မရှိသေးပါ"}, 404)
                return self.send_json({"ok": True, "account": random.choice(accs)})

        if path == "/api/admin/player_report":
            uid = (qs.get("uid") or [""])[0].strip()
            d_flt = (qs.get("date") or [""])[0].strip()
            m_flt = (qs.get("month") or [""])[0].strip()
            with DB_LOCK:
                rep = build_player_report(uid, d_flt, m_flt)
                if not rep:
                    return self.send_json({"ok": False, "error": "Player ID မတွေ့ပါ"}, 404)
                return self.send_json({"ok": True, "report": rep})

        if path == "/api/admin/state":
            cur_p = get_current_period()
            sec_rem = 59 - datetime.now().second
            with DB_LOCK:
                pending_gogo = [b for b in DB["bets"] if b.get("game") == "gogo" and b.get("status") == "Pending" and str(b.get("period")) == cur_p]
                pool = {"period": cur_p, "timeRemaining": sec_rem, "Big": 0.0, "Small": 0.0, "Green": 0.0, "Red": 0.0, "Violet": 0.0, "nums": {str(i): 0.0 for i in range(10)}}
                for b in pending_gogo:
                    pk, amt = b.get("pick", ""), float(b.get("amount", 0))
                    if pk in pool: pool[pk] += amt
                    elif pk.startswith("Number "):
                        n = pk.split(" ")[1]
                        if n in pool["nums"]: pool["nums"][n] += amt

                self.send_json({
                    "config": DB["config"], "payment_accounts": DB.get("payment_accounts", []),
                    "gift_codes": DB.get("gift_codes", []), "forced_gogo": DB.get("forced_gogo"),
                    "broadcasts": DB["broadcasts"], "finance": DB["finance"], "users": DB["users"],
                    "bets": DB["bets"][:80], "snake_matches": DB.get("snake_matches", [])[:50],
                    "nightly_batches": DB.get("nightly_batches", [])[:25],
                    "current_pool": pool, "audit_logs": DB["audit_logs"]
                })
            return

        super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        body = self.read_json()

        if path == "/api/login":
            phone, pw = str(body.get("phone", "")).strip(), str(body.get("password", "")).strip()
            with DB_LOCK:
                u = next((x for x in DB["users"] if x["phone"] == phone or x["uid"] == phone), None)
                if not u: return self.send_json({"ok": False, "error": "Account not found!"}, 404)
                if u.get("banned"): return self.send_json({"ok": False, "error": "Account suspended"}, 403)
                if u.get("password") != pw: return self.send_json({"ok": False, "error": "Incorrect password!"}, 401)
                return self.send_json({"ok": True, "user": u})

        if path == "/api/register":
            phone, pw = str(body.get("phone", "")).strip(), str(body.get("password", "")).strip()
            inv = str(body.get("inviteCode", "000001")).strip()
            if len(phone) < 6 or len(pw) < 4:
                return self.send_json({"ok": False, "error": "ဖုန်းနံပါတ်နှင့် စကားဝှက် မှန်ကန်စွာထည့်ပါ"}, 400)
            with DB_LOCK:
                if any(u["phone"] == phone for u in DB["users"]):
                    return self.send_json({"ok": False, "error": "ဤဖုန်းနံပါတ် မှတ်ပုံတင်ပြီးသားဖြစ်ပါသည်"}, 400)
                nxt = len(DB["users"]) + 1
                uid = f"{nxt:06d}"
                new_u = {
                    "uid": uid, "tg_id": "", "tg_username": "WebUser", "tg_name": f"Player {uid}",
                    "phone": phone, "nickname": f"Player {uid}", "avatar": "🐍", "language": "my",
                    "password": pw, "invitedBy": inv, "balance": 0.0, "commissionBalance": 0.0,
                    "totalBonusEarned": 0.0, "vip": 0, "exp": 0.0, "totalDeposit": 0.0,
                    "checkinStreak": 0, "lastCheckin": "", "lastWheelSpin": "",
                    "boundPayment": {"kpay_phone": "", "kpay_name": "", "wave_phone": "", "wave_name": "", "locked": False},
                    "bonusHistory": [], "banned": False, "outcomeControl": "normal", "createdAt": now_str()
                }
                DB["users"].append(new_u)
                save_db(DB)
                return self.send_json({"ok": True, "user": new_u})

        # --- SNAKE ARENA MATCHMAKING & SAFE SPAWN ---
        if path == "/api/snake/start":
            uid = str(body.get("uid", ""))
            mode = body.get("mode", "Easy")
            if mode not in SNAKE_MODES:
                return self.send_json({"ok": False, "error": "Invalid Snake mode"}, 400)
            cfg = SNAKE_MODES[mode]
            fee = cfg["fee"]
            with DB_LOCK:
                if DB["config"].get("maintenance_mode") or not DB["config"].get("enable_snake", True):
                    return self.send_json({"ok": False, "error": "Snake Arena ခေတ္တပိတ်ထားပါသည်"}, 503)
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if not u or u.get("banned"):
                    return self.send_json({"ok": False, "error": "Account suspended"}, 403)
                if float(u["balance"]) < fee:
                    return self.send_json({"ok": False, "error": f"{mode} ဝင်ကြေး {fee:,.0f} ကျပ် လက်ကျန်ငွေ မလုံလောက်ပါ"}, 400)

                u["balance"] = round(float(u["balance"]) - fee, 2)
                now_ts = time.time()
                room = SNAKE_ROOMS.get(mode)
                max_p = int(DB["config"].get("snake_max_players", 20))
                bot_cnt = int(DB["config"].get("snake_bot_count", 5))
                kill_lim = int(DB["config"].get("snake_kill_limit", 15))
                dur_sec = int(DB["config"].get("snake_duration_sec", 300))

                if not room or now_ts > room["closes_at"] or len(room["players"]) >= (max_p - bot_cnt):
                    wait_sec = random.randint(3, 10)
                    room = {"room_id": f"RM_{mode}_{int(now_ts)}", "mode": mode, "closes_at": now_ts + wait_sec, "players": {}}
                    SNAKE_ROOMS[mode] = room

                dist = random.uniform(250, 900)
                sx, sy = round(dist * random.choice([-1, 1]) * 0.7, 1), round(dist * random.choice([-1, 1]) * 0.7, 1)

                match_id = f"SNK{int(now_ts*1000)}_{uid}"
                room["players"][uid] = {
                    "uid": uid, "name": u.get("nickname", f"Player {uid}"),
                    "x": sx, "y": sy, "angle": 0, "score": 15, "alive": True, "updated": now_ts
                }
                SNAKE_SESSIONS[match_id] = {
                    "match_id": match_id, "room_id": room["room_id"], "uid": uid, "mode": mode,
                    "fee": fee, "kill_reward": cfg["kill_reward"], "admin_cut": cfg["admin_cut"],
                    "kills": 0, "earned": 0.0, "active": True, "kill_limit": kill_lim
                }
                save_db(DB)
                return self.send_json({
                    "ok": True, "match_id": match_id, "room_id": room["room_id"], "mode": mode,
                    "fee": fee, "kill_reward": cfg["kill_reward"],
                    "spawn_x": sx, "spawn_y": sy,
                    "wait_sec": max(3, int(room["closes_at"] - now_ts)),
                    "max_players": max_p, "bot_count": bot_cnt, "kill_limit": kill_lim,
                    "duration_sec": dur_sec, "balance": u["balance"],
                    "human_count": len(room["players"])
                })

        if path == "/api/snake/sync_pos":
            uid = str(body.get("uid", ""))
            mode = body.get("mode", "Easy")
            room = SNAKE_ROOMS.get(mode)
            if not room:
                return self.send_json({"ok": True, "peers": []})
            now_ts = time.time()
            with DB_LOCK:
                if uid in room["players"]:
                    room["players"][uid].update({
                        "x": float(body.get("x", 0)),
                        "y": float(body.get("y", 0)),
                        "angle": float(body.get("angle", 0)),
                        "score": int(body.get("score", 15)),
                        "alive": bool(body.get("alive", True)),
                        "updated": now_ts
                    })
                peers = [
                    p for p_uid, p in room["players"].items()
                    if p_uid != uid and p.get("alive") and (now_ts - p.get("updated", 0) < 6)
                ]
                return self.send_json({"ok": True, "peers": peers})

        if path == "/api/snake/kill":
            uid = str(body.get("uid", ""))
            match_id = str(body.get("match_id", ""))
            sess = SNAKE_SESSIONS.get(match_id)
            if not sess or not sess["active"] or sess["uid"] != uid:
                return self.send_json({"ok": False, "error": "Invalid match"}, 400)
            with DB_LOCK:
                sess["kills"] += 1
                kills = sess["kills"]
                kill_limit = int(sess["kill_limit"])
                if kills < kill_limit:
                    sess["earned"] = round(sess["earned"] + sess["kill_reward"], 2)
                else:
                    # >15 kills rule: player cannot win if kills exceed limit
                    sess["earned"] = 0.0
                return self.send_json({
                    "ok": True, "kills": kills, "over_limit": kills > kill_limit,
                    "kill_reward": sess["kill_reward"], "earned": sess["earned"]
                })

        if path == "/api/snake/finish":
            uid = str(body.get("uid", ""))
            match_id = str(body.get("match_id", ""))
            outcome = str(body.get("outcome", "win"))
            sess = SNAKE_SESSIONS.get(match_id)
            if not sess or sess["uid"] != uid:
                return self.send_json({"ok": False, "error": "Session ended"}, 400)
            with DB_LOCK:
                room = SNAKE_ROOMS.get(sess["mode"])
                if room and uid in room["players"]:
                    room["players"][uid]["alive"] = False
                if not sess["active"]:
                    u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                    return self.send_json({"ok": True, "payout": 0.0, "kills": sess["kills"], "balance": u["balance"] if u else 0})

                sess["active"] = False
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                kill_limit = int(sess["kill_limit"])

                # Player loses if they crashed into a bot's body (outcome == 'died') OR if kills > 15
                if outcome == "died" or sess["kills"] > kill_limit:
                    payout = 0.0
                    status_lbl = "Lose (Eliminated)" if outcome == "died" else f"Lose (> {kill_limit} Kills)"
                else:
                    payout = round(sess["fee"] + sess["earned"], 2) if sess["kills"] > 0 else round(sess["fee"], 2)
                    status_lbl = f"Win ({sess['kills']} Kills)"
                    if u and payout > 0:
                        u["balance"] = round(float(u["balance"]) + payout, 2)

                DB["snake_matches"].insert(0, {
                    "match_id": match_id, "uid": uid, "mode": sess["mode"],
                    "fee": sess["fee"], "kills": sess["kills"], "payout": payout,
                    "status": status_lbl, "time": now_str()
                })
                DB["snake_matches"] = DB["snake_matches"][:300]
                save_db(DB)
                return self.send_json({"ok": True, "payout": payout, "kills": sess["kills"], "status": status_lbl, "balance": u["balance"] if u else 0})

        # --- GO GO 1-MIN BET ---
        if path == "/api/bet":
            uid = str(body.get("uid", ""))
            pick = str(body.get("pick", ""))
            amt = float(body.get("amount", 0))
            sec_rem = 59 - datetime.now().second
            with DB_LOCK:
                if sec_rem <= 10:
                    return self.send_json({"ok": False, "error": "⏳ နောက်ဆုံး ၁၀ စက္ကန့် Bet ပိတ်ထားပါသည်!"}, 400)
                if DB["config"].get("maintenance_mode") or not DB["config"].get("enable_gogo", True):
                    return self.send_json({"ok": False, "error": "Go Go ဂိမ်း ခေတ္တပိတ်ထားပါသည်"}, 503)
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if not u or u.get("banned"):
                    return self.send_json({"ok": False, "error": "Account suspended"}, 403)
                if amt < 100 or float(u["balance"]) < amt:
                    return self.send_json({"ok": False, "error": "အနည်းဆုံး 100 ကျပ် (သို့) လက်ကျန်ငွေ မလုံလောက်ပါ"}, 400)

                period = get_current_period()
                u["balance"] = round(float(u["balance"]) - amt, 2)
                DB["bets"].insert(0, {"uid": uid, "user": f"ID:{uid}", "game": "gogo", "period": period, "pick": pick, "amount": amt, "status": "Pending", "payout": 0, "time": now_str()})
                DB["bets"] = DB["bets"][:1000]
                save_db(DB)
                return self.send_json({"ok": True, "balance": u["balance"], "period": period})

        # --- DAILY CHECK-IN, LUCKY WHEEL & GIFT CODE ---
        if path == "/api/bonus":
            uid, b_type = str(body.get("uid", "")), body.get("type", "checkin")
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if not u: return self.send_json({"ok": False, "error": "User not found"}, 404)

                if b_type == "checkin":
                    if u.get("lastCheckin") == today_str():
                        return self.send_json({"ok": False, "error": "ဒီနေ့အတွက် ဘောနပ်စ် ယူပြီးပါပြီ!"}, 400)
                    lc = u.get("lastCheckin", "")
                    cur = int(u.get("checkinStreak", 0))
                    next_day = 1 if (lc != yesterday_str() or cur >= 7) else cur + 1
                    rews = DB["config"].get("checkin_rewards", [100, 200, 300, 500, 800, 1200, 2500])
                    amt = float(rews[next_day - 1])
                    u["checkinStreak"] = next_day
                    u["lastCheckin"] = today_str()
                    credit_bonus(u, amt, f"Today Bonus (Day {next_day})", f"7 ရက်ဆက်တိုက် ဆုကြေး Day {next_day}")
                    save_db(DB)
                    return self.send_json({"ok": True, "amount": amt, "balance": u["balance"]})

                elif b_type == "wheel":
                    if u.get("lastWheelSpin") == today_str():
                        return self.send_json({"ok": False, "error": "ဒီနေ့အတွက် ဘီးလှည့်ပြီးပါပြီ!"}, 400)
                    prizes = DB["config"].get("wheel_prizes", [0, 100, 200, 500, 1000, 2000])
                    idx = random.randrange(len(prizes))
                    amt = float(prizes[idx])
                    u["lastWheelSpin"] = today_str()
                    if amt > 0:
                        credit_bonus(u, amt, "Lucky Wheel", "နေ့စဉ် ကံစမ်းမဲ ဘီးလှည့်ဆုကြေး")
                    save_db(DB)
                    return self.send_json({"ok": True, "index": idx, "amount": amt, "balance": u["balance"]})

                elif b_type == "gift":
                    code = str(body.get("code", "")).strip().upper()
                    gc = next((g for g in DB.get("gift_codes", []) if str(g.get("code", "")).upper() == code), None)
                    if not gc:
                        return self.send_json({"ok": False, "error": "Gift Code မှားယွင်းနေပါသည်!"}, 400)
                    claimed_by = gc.setdefault("claimed_by", [])
                    if uid in claimed_by:
                        return self.send_json({"ok": False, "error": "ဤ Gift Code ကို အသုံးပြုပြီးပါပြီ!"}, 400)
                    max_c = int(gc.get("max_claims", 1))
                    if len(claimed_by) >= max_c:
                        return self.send_json({"ok": False, "error": "Gift Code အရေအတွက် ပြည့်သွားပါပြီ!"}, 400)
                    amt = round(float(gc.get("total_pool", 0)) / max(1, max_c), 2) if gc.get("mode") == "split" else float(gc.get("amount", 0))
                    claimed_by.append(uid)
                    credit_bonus(u, amt, "Gift Code", f"Gift Code ({code}) ထုတ်ယူခြင်း")
                    save_db(DB)
                    return self.send_json({"ok": True, "amount": amt, "balance": u["balance"]})

        # --- BIND PAYMENT ACCOUNT ---
        if path == "/api/bind_payment":
            uid = str(body.get("uid", ""))
            kp_p, kp_n = str(body.get("kpay_phone", "")).strip(), str(body.get("kpay_name", "")).strip()
            wv_p, wv_n = str(body.get("wave_phone", "")).strip(), str(body.get("wave_name", "")).strip()
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if not u: return self.send_json({"ok": False, "error": "User not found"}, 404)
                if (u.get("boundPayment") or {}).get("locked"):
                    return self.send_json({"ok": False, "error": "မှတ်ပုံတင်ပြီးသားဖြစ်၍ Admin မှသာ ပြင်ဆင်နိုင်ပါသည်"}, 403)
                if not ((kp_p and kp_n) or (wv_p and wv_n)):
                    return self.send_json({"ok": False, "error": "KBZPay သို့မဟုတ် WavePay ဖုန်းနံပါတ်နှင့် အမည် ပြည့်စုံစွာထည့်ပါ"}, 400)
                u["boundPayment"] = {"kpay_phone": kp_p, "kpay_name": kp_n, "wave_phone": wv_p, "wave_name": wv_n, "locked": True}
                save_db(DB)
                return self.send_json({"ok": True})

        # --- DEPOSIT & WITHDRAW (MIN 500 MMK) ---
        if path == "/api/finance":
            uid = str(body.get("uid", ""))
            amt = float(body.get("amount", 0))
            f_type = body.get("type", "Deposit")
            method = str(body.get("method", "KBZPAY")).upper()
            ref_str = str(body.get("ref", "")).strip()
            receipt_img = str(body.get("receiptImage", "")).strip()
            receiver_info = str(body.get("receiverInfo", "")).strip()

            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if not u or u.get("banned"):
                    return self.send_json({"ok": False, "error": "Unauthorized"}, 403)
                bp = u.get("boundPayment") or {}
                if not bp.get("locked"):
                    return self.send_json({"ok": False, "error": "KBZPay သို့မဟုတ် WavePay အကောင့် အရင်မှတ်ပုံတင်ပါ!"}, 400)
                if method == "KBZPAY" and not bp.get("kpay_phone"):
                    return self.send_json({"ok": False, "error": "သင့်အကောင့်တွင် KBZPay မရှိပါ! WavePay ဖြင့်သာ ပြုလုပ်ပါ"}, 400)
                if method == "WAVEPAY" and not bp.get("wave_phone"):
                    return self.send_json({"ok": False, "error": "သင့်အကောင့်တွင် WavePay မရှိပါ! KBZPay ဖြင့်သာ ပြုလုပ်ပါ"}, 400)

                min_amt = float(DB["config"].get("min_deposit_amt", 500))
                if amt < min_amt:
                    return self.send_json({"ok": False, "error": f"အနည်းဆုံး {min_amt:,.0f} ကျပ် ဖြစ်ပါသည်"}, 400)

                bound_desc = f"KBZPay: {bp['kpay_phone']} ({bp['kpay_name']})" if method == "KBZPAY" else f"WavePay: {bp['wave_phone']} ({bp['wave_name']})"
                if f_type == "Deposit":
                    full_ref = f"TX:{ref_str} | From: {bound_desc} -> {receiver_info}"
                else:
                    if float(u["balance"]) < amt:
                        return self.send_json({"ok": False, "error": "လက်ကျန်ငွေ မလုံလောက်ပါ"}, 400)
                    u["balance"] = round(float(u["balance"]) - amt, 2)
                    full_ref = bound_desc

                req = {
                    "id": body.get("id", f"TX{int(time.time())}"),
                    "type": f_type, "uid": uid, "user": f"ID:{uid}", "method": method,
                    "txId": ref_str, "ref": full_ref, "receiptImage": receipt_img,
                    "amount": amt, "youGet": amt, "status": "Pending", "remarks": "", "time": now_str()
                }
                DB["finance"].insert(0, req)
                save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/update_settings":
            uid = str(body.get("uid", ""))
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if u:
                    if body.get("nickname"): u["nickname"] = str(body["nickname"]).strip()[:24]
                    if body.get("avatar"): u["avatar"] = str(body["avatar"]).strip()[:8]
                    if body.get("language") in ("my", "en"): u["language"] = body["language"]
                    save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/change_password":
            uid = str(body.get("uid", ""))
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if not u or u.get("password") != str(body.get("oldPassword", "")):
                    return self.send_json({"ok": False, "error": "လက်ရှိစကားဝှက် မှားယွင်းနေပါသည်"}, 401)
                u["password"] = str(body.get("newPassword", "")).strip()
                save_db(DB)
            return self.send_json({"ok": True})

        # --- ADMIN ENDPOINTS ---
        if path == "/api/admin/login":
            un, pw = str(body.get("username", "")).strip(), str(body.get("password", "")).strip()
            with DB_LOCK:
                adm = next((a for a in DB["admins"] if a["username"] == un and a["password"] == pw), None)
                if not adm: return self.send_json({"ok": False, "error": "Invalid Admin Login"}, 401)
                add_audit(un, "Admin Logged In")
                save_db(DB)
                return self.send_json({"ok": True, "admin": {"username": adm["username"], "role": adm["role"]}})

        if path == "/api/admin/nightly_reset":
            actor = body.get("actor", "admin")
            include_master = bool(body.get("include_master", False))
            with DB_LOCK:
                batch = execute_nightly_zero_reset(actor, include_master)
                return self.send_json({"ok": True, "batch": batch})

        if path == "/api/admin/force_result":
            with DB_LOCK:
                DB["forced_gogo"] = body.get("num")
                add_audit(body.get("actor", "admin"), f"Force Go Go -> {body.get('num')}")
                save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/finance_action":
            tx_id, status, remarks, actor = body.get("id"), body.get("status"), body.get("remarks", ""), body.get("actor", "admin")
            with DB_LOCK:
                req = next((x for x in DB["finance"] if x["id"] == tx_id), None)
                if req and req["status"] == "Pending":
                    req["status"], req["remarks"], req["handledBy"] = status, remarks, actor
                    u = next((x for x in DB["users"] if str(x["uid"]) == str(req["uid"])), None)
                    if status == "Approved" and req["type"] == "Deposit" and u:
                        u["balance"] = round(float(u["balance"]) + float(req.get("youGet", req["amount"])), 2)
                        if u.get("tg_id"):
                            send_tg_message(u["tg_id"], f"✅ သင်၏ ငွေသွင်းမှု <b>K{req['amount']:,.0f}</b> အတည်ပြုပြီးပါပြီ။ လက်ကျန်ငွေ: <b>K{u['balance']:,.2f}</b>")
                    elif status == "Rejected" and req["type"] == "Withdraw" and u:
                        u["balance"] = round(float(u["balance"]) + float(req["amount"]), 2)
                    add_audit(actor, f"{status} {req['type']} {tx_id}")
                    save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/config":
            with DB_LOCK:
                DB["config"].update(body.get("config") or {})
                add_audit(body.get("actor", "admin"), "Updated Rules / Config")
                save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/payment_accounts":
            with DB_LOCK:
                DB["payment_accounts"] = body.get("accounts", [])
                add_audit(body.get("actor", "admin"), "Updated Payment Accounts")
                save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/gift_code_save":
            code = str(body.get("code", "")).strip().upper()
            mode = body.get("mode", "fixed")
            amount = float(body.get("amount", 0))
            total_pool = float(body.get("total_pool", 0))
            max_claims = max(1, int(body.get("max_claims", 1)))
            actor = body.get("actor", "admin")
            if not code: return self.send_json({"ok": False, "error": "Code ထည့်ပါ"}, 400)
            with DB_LOCK:
                DB["gift_codes"] = [g for g in DB.get("gift_codes", []) if g["code"] != code]
                DB["gift_codes"].insert(0, {"code": code, "mode": mode, "amount": amount, "total_pool": total_pool, "max_claims": max_claims, "claimed_by": []})
                add_audit(actor, f"Created Gift Code {code}")
                save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/gift_code_delete":
            code = str(body.get("code", "")).upper()
            with DB_LOCK:
                DB["gift_codes"] = [g for g in DB.get("gift_codes", []) if g["code"] != code]
                save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/edit_player_payment":
            uid = str(body.get("uid", ""))
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if u:
                    kp_p, kp_n = str(body.get("kpay_phone", "")).strip(), str(body.get("kpay_name", "")).strip()
                    wv_p, wv_n = str(body.get("wave_phone", "")).strip(), str(body.get("wave_name", "")).strip()
                    u["boundPayment"] = {"kpay_phone": kp_p, "kpay_name": kp_n, "wave_phone": wv_p, "wave_name": wv_n, "locked": bool(kp_p or wv_p)}
                    add_audit(body.get("actor", "admin"), f"Edited Payment Account ID {uid}")
                    save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/send_bonus":
            uid, amt, note, actor = str(body.get("uid", "")), float(body.get("amount", 0)), str(body.get("note", "")).strip() or "Admin Bonus", body.get("actor", "admin")
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if u and amt > 0:
                    credit_bonus(u, amt, f"Admin ({actor})", note)
                    add_audit(actor, f"Sent Bonus K{amt:,.0f} to ID {uid} | {note}")
                    save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/user_action":
            uid, act, actor = str(body.get("uid", "")), body.get("action"), body.get("actor", "admin")
            with DB_LOCK:
                u = next((x for x in DB["users"] if str(x["uid"]) == uid), None)
                if u:
                    if act == "balance":
                        amt = float(body.get("amount", 0))
                        u["balance"] = round(float(u["balance"]) + amt, 2) if body.get("op") == "add" else max(0.0, round(float(u["balance"]) - amt, 2))
                    elif act == "ban": u["banned"] = not u.get("banned", False)
                    elif act == "reset_pw": u["password"] = str(body.get("newPassword", "123456"))
                    elif act == "outcome": u["outcomeControl"] = str(body.get("outcomeControl", "normal"))
                    add_audit(actor, f"ID {uid}: {act}")
                    save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/broadcast":
            with DB_LOCK:
                DB["broadcasts"].insert(0, {"id": int(time.time()), "target_uid": "ALL", "title": body.get("title", ""), "text": body.get("text", ""), "time": now_str()})
                save_db(DB)
            return self.send_json({"ok": True})

        if path == "/api/admin/broadcast_delete":
            with DB_LOCK:
                DB["broadcasts"] = [b for b in DB["broadcasts"] if b["id"] != body.get("id")]
                save_db(DB)
            return self.send_json({"ok": True})

        self.send_json({"error": "Not found"}, 404)

if __name__ == "__main__":
    threading.Thread(target=gogo_worker, daemon=True).start()
    threading.Thread(target=telegram_bot_polling, daemon=True).start()
    print(f"\n🌈 Rainbow Worms Zone Landscape & Go Go Server Started on Port {PORT}!")
    ThreadingHTTPServer(("0.0.0.0", PORT), RainbowHandler).serve_forever()
