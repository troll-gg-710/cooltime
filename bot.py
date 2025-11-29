import discord
from discord.ext import commands, tasks
import datetime
import json
import os

# ================================
# 設定：ここを書き換えて使う
# ================================
TOKEN = "YOUR_BOT_TOKEN_HERE"          # あなたのBotトークンをここに入れる
NOTIFY_CHANNEL_ID = 123456789012345678  # 通知を送りたいチャンネルID

# ------------------------
# Bot / 基本設定
# ------------------------
intents = discord.Intents.default()
bot = commands.Bot(command_prefix="/", intents=intents)

COOLDOWN_FILE = "cooldowns.json"
NAME_FILE = "names.json"

# ================================
# 初期登録する名称（強盗名）
# ================================
PRESET_NAMES = [
    "ボブキャット強盗",
    "客船強盗",
    "パレト銀行強盗",
    "ユニオン強盗",
    "パシフィック銀行強盗",
    "飛行場襲撃",
    "アーティファクト",
    "オイルリグ",
    "カジノ強盗",
    "ヒューメイン研究所",
]

# ================================
# 強盗ごとのボタン色
# ================================
# discord.ButtonStyle.primary   = 青
# discord.ButtonStyle.secondary = グレー
# discord.ButtonStyle.success   = 緑
# discord.ButtonStyle.danger    = 赤
COLOR_MAP = {
    "ボブキャット強盗": discord.ButtonStyle.danger,     # 赤
    "客船強盗":       discord.ButtonStyle.primary,    # 青
    "パレト銀行強盗":   discord.ButtonStyle.success,    # 緑
    "ユニオン強盗":     discord.ButtonStyle.success,    # 緑
    "パシフィック銀行強盗": discord.ButtonStyle.success, # 緑
    "飛行場襲撃":       discord.ButtonStyle.danger,    # 赤
    "アーティファクト": discord.ButtonStyle.secondary, # グレー
    "オイルリグ":       discord.ButtonStyle.primary,    # 青
    "カジノ強盗":       discord.ButtonStyle.danger,    # 赤
    "ヒューメイン研究所": discord.ButtonStyle.secondary, # グレー
}

# ================================
# JSON helper
# ================================
def load_json(filename, default):
    if not os.path.exists(filename):
        return default
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(filename, data):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# ================================
# データ読み込み
# ================================
raw_cooldowns = load_json(COOLDOWN_FILE, {})
cooldowns = {}
for name, v in raw_cooldowns.items():
    try:
        end_dt = datetime.datetime.fromisoformat(v["end"])
    except Exception:
        continue
    cooldowns[name] = {
        "end": end_dt,
        "duration": v.get("duration", 0),
        "warned": v.get("warned", False),
    }

names = load_json(NAME_FILE, [])

# 初回はプリセットを登録
if not names:
    names = PRESET_NAMES.copy()
    save_json(NAME_FILE, names)


# ================================
# 共通：クールタイム保存
# ================================
def save_cooldowns():
    raw = {}
    for name, v in cooldowns.items():
        raw[name] = {
            "end": v["end"].isoformat(),
            "duration": v["duration"],
            "warned": v["warned"],
        }
    save_json(COOLDOWN_FILE, raw)


# ================================
# 名称追加モーダル
# ================================
class NameAddModal(discord.ui.Modal, title="名称追加"):
    new_name = discord.ui.TextInput(
        label="新しい名称",
        placeholder="例：新しい強盗名",
        required=True,
        max_length=32,
    )

    async def on_submit(self, interaction: discord.Interaction):
        name = str(self.new_name.value).strip()
        if not name:
            await interaction.response.send_message("⚠️ 名称が空です。", ephemeral=True)
            return

        if name in names:
            await interaction.response.send_message("⚠️ 既に登録されています。", ephemeral=True)
            return

        names.append(name)
        save_json(NAME_FILE, names)
        await interaction.response.send_message(f"✅ **{name}** を追加しました！", ephemeral=True)


# ================================
# 手動延長モーダル
# ================================
class EditTimeModal(discord.ui.Modal, title="手動で時間を編集"):
    minutes = discord.ui.TextInput(
        label="延長する分数（例：45）",
        placeholder="数値のみ",
        required=True,
    )

    def __init__(self, name: str):
        super().__init__()
        self.name = name

    async def on_submit(self, interaction: discord.Interaction):
        try:
            m = int(str(self.minutes.value).strip())
        except ValueError:
            await interaction.response.send_message("⚠️ 数値のみ入力してください。", ephemeral=True)
            return

        if self.name not in cooldowns:
            await interaction.response.send_message("⚠️ すでに終了しています。", ephemeral=True)
            return

        cooldowns[self.name]["end"] += datetime.timedelta(minutes=m)
        save_cooldowns()
        await interaction.response.send_message(
            f"⏫ **{self.name}** を **+{m}分** 延長しました！",
            ephemeral=False,
        )


# ================================
# メインメニューUI
# ================================
class MenuView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="名称追加", style=discord.ButtonStyle.blurple)
    async def add_name(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(NameAddModal())

    @discord.ui.button(label="クールタイム開始", style=discord.ButtonStyle.green)
    async def start_cd(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not names:
            await interaction.response.send_message("⚠️ 名称がありません。", ephemeral=True)
            return

        await interaction.response.send_message(
            "開始する強盗を選んでください：",
            view=RobberyButtonView(),
            ephemeral=True,
        )

    @discord.ui.button(label="クールタイム編集", style=discord.ButtonStyle.gray)
    async def edit_cd(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not cooldowns:
            await interaction.response.send_message("⛔ 現在進行中のクールタイムはありません。", ephemeral=True)
            return

        await interaction.response.send_message(
            "編集する名称を選択：",
            view=EditSelectView(),
            ephemeral=True,
        )


# ================================
# 強盗ボタン（色付き）
# ================================
class RobberyButton(discord.ui.Button):
    def __init__(self, name: str):
        style = COLOR_MAP.get(name, discord.ButtonStyle.primary)
        super().__init__(label=name, style=style)
        self.name = name

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            f"**{self.name}** の時間を選択：",
            view=TimeInputView(self.name),
            ephemeral=True,
        )


class RobberyButtonView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        # Discord の View は最大25コンポーネントなので注意（今は10個なのでOK）
        for name in names:
            self.add_item(RobberyButton(name))


# ================================
# 編集用セレクト
# ================================
class EditSelect(discord.ui.Select):
    def __init__(self):
        options = [discord.SelectOption(label=n) for n in cooldowns.keys()]
        super().__init__(placeholder="編集する名称を選択", options=options)

    async def callback(self, interaction: discord.Interaction):
        name = self.values[0]
        await interaction.response.send_message(
            f"🔧 **{name}** の編集メニュー",
            view=EditMenuView(name),
            ephemeral=True,
        )


class EditSelectView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(EditSelect())


# ================================
# 編集メニュー（+10/+30/手動/終了）
# ================================
class EditMenuView(discord.ui.View):
    def __init__(self, name: str):
        super().__init__(timeout=None)
        self.name = name

    @discord.ui.button(label="+10分", style=discord.ButtonStyle.green)
    async def plus_10(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.name not in cooldowns:
            await interaction.response.send_message("⚠️ すでに終了しています。", ephemeral=True)
            return
        cooldowns[self.name]["end"] += datetime.timedelta(minutes=10)
        save_cooldowns()
        await interaction.response.send_message(f"⏫ **{self.name}** を +10分 延長しました。", ephemeral=False)

    @discord.ui.button(label="+30分", style=discord.ButtonStyle.green)
    async def plus_30(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.name not in cooldowns:
            await interaction.response.send_message("⚠️ すでに終了しています。", ephemeral=True)
            return
        cooldowns[self.name]["end"] += datetime.timedelta(minutes=30)
        save_cooldowns()
        await interaction.response.send_message(f"⏫ **{self.name}** を +30分 延長しました。", ephemeral=False)

    @discord.ui.button(label="手動編集", style=discord.ButtonStyle.blurple)
    async def manual(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.name not in cooldowns:
            await interaction.response.send_message("⚠️ すでに終了しています。", ephemeral=True)
            return
        await interaction.response.send_modal(EditTimeModal(self.name))

    @discord.ui.button(label="終了", style=discord.ButtonStyle.red)
    async def end(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.name in cooldowns:
            del cooldowns[self.name]
            save_cooldowns()
            await interaction.response.send_message(f"🛑 **{self.name}** を終了しました。", ephemeral=False)
        else:
            await interaction.response.send_message("⚠️ すでに終了しています。", ephemeral=True)


# ================================
# 時間選択ボタン
# ================================
class TimeInputView(discord.ui.View):
    def __init__(self, name: str):
        super().__init__(timeout=None)
        self.name = name

    @discord.ui.button(label="30分", style=discord.ButtonStyle.green)
    async def t30(self, interaction: discord.Interaction, button: discord.ui.Button):
        await start_cd(self.name, 30, interaction)

    @discord.ui.button(label="60分", style=discord.ButtonStyle.green)
    async def t60(self, interaction: discord.Interaction, button: discord.ui.Button):
        await start_cd(self.name, 60, interaction)

    @discord.ui.button(label="120分", style=discord.ButtonStyle.green)
    async def t120(self, interaction: discord.Interaction, button: discord.ui.Button):
        await start_cd(self.name, 120, interaction)


async def start_cd(name: str, minutes: int, interaction: discord.Interaction):
    now = datetime.datetime.now()
    end = now + datetime.timedelta(minutes=minutes)

    cooldowns[name] = {
        "end": end,
        "duration": minutes,
        "warned": False,
    }
    save_cooldowns()

    await interaction.response.send_message(
        f"▶️ **{name}** を **{minutes}分** 開始しました！\n"
        f"終了時刻：{end.strftime('%H:%M')}",
        ephemeral=False,
    )


# ================================
# コマンド
# ================================
@bot.command()
async def menu(ctx: commands.Context):
    """クールタイム管理メニューを表示"""
    await ctx.send("🛠 **クールタイム管理メニュー**", view=MenuView())


@bot.command()
async def list(ctx: commands.Context):
    """現在進行中のクールタイム一覧を表示"""
    if not cooldowns:
        await ctx.send("⛔ 現在進行中のクールタイムはありません。")
        return

    now = datetime.datetime.now()
    msg_lines = ["📋 **クールタイム一覧**", ""]
    for name, v in cooldowns.items():
        remain_min = int((v["end"] - now).total_seconds() // 60)
        end_str = v["end"].strftime("%H:%M")
        msg_lines.append(f"🔹 **{name}**：あと **{remain_min}分**（終了 {end_str}）")

    await ctx.send("\n".join(msg_lines))


# ================================
# 自動チェックループ
# ================================
@tasks.loop(seconds=30)
async def check_cooldowns():
    now = datetime.datetime.now()
    channel = bot.get_channel(NOTIFY_CHANNEL_ID)
    if channel is None:
        return

    changed = False

    for name, v in list(cooldowns.items()):
        end = v["end"]

        # 10分前
        if not v["warned"] and now >= end - datetime.timedelta(minutes=10) and now < end:
            await channel.send(f"⏰ **{name}** の終了10分前です！")
            v["warned"] = True
            changed = True

        # 終了
        if now >= end:
            await channel.send(f"🔔 **{name}** のクールタイムが終了しました！")
            del cooldowns[name]
            changed = True

    if changed:
        save_cooldowns()


@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")
    check_cooldowns.start()


# ================================
# エントリーポイント
# ================================
if __name__ == "__main__":
    if TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("⚠ TOKEN を設定してください。")
    else:
        bot.run(TOKEN)
