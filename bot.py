import os
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

# ===== KONFIGURATION =====
BOT_TOKEN      = os.getenv("BOT_TOKEN")
VERIFY_EMOJI   = os.getenv("VERIFY_EMOJI", "✅")
VERIFY_CHANNEL = os.getenv("VERIFY_CHANNEL", "1481002050685898863")
ROLE_ID        = int(os.getenv("ROLE_ID", "1481001921153077309"))

# ===== BOT SETUP =====
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.reactions = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Speichert die Verify-Nachrichten-ID im RAM
verify_message_id: int | None = None


# ===== VERIFY EMBED SENDEN =====
async def send_verify_embed(channel: discord.TextChannel) -> discord.Message:
    embed = discord.Embed(
        title="🔐  Verifizierung · Magga Community",
        description=(
            "Willkommen auf dem **Magga Community** Server!\n\n"
            "Um Zugang zu allen Channels zu erhalten, reagiere mit "
            f"**{VERIFY_EMOJI}** auf diese Nachricht.\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        ),
        color=0x5865F2,   # Discord Blurple
    )
    embed.add_field(
        name="📋  Warum Verifizierung?",
        value="So halten wir Bots und Spam von unserem Server fern.",
        inline=False,
    )
    embed.add_field(
        name="⚡  Wie funktioniert es?",
        value=f"Klicke auf {VERIFY_EMOJI} unten → Rolle wird sofort vergeben.",
        inline=False,
    )
    embed.set_footer(
        text="Magga Community Bot  •  Nur einmal nötig",
    )

    msg = await channel.send(embed=embed)
    await msg.add_reaction(VERIFY_EMOJI)
    return msg


# ===== BOT READY =====
@bot.event
async def on_ready():
    global verify_message_id

    print(f"✅ Magga Verify Bot online als {bot.user} (ID: {bot.user.id})")
    print(f"   Verify-Emoji  : {VERIFY_EMOJI}")
    print(f"   Rolle-ID      : {ROLE_ID}")
    print(f"   Channel-ID    : {VERIFY_CHANNEL}")

    channel = bot.get_channel(int(VERIFY_CHANNEL))
    if not channel:
        print(f"❌ Channel {VERIFY_CHANNEL} nicht gefunden!")
        return

    # Prüfen ob schon eine Verify-Nachricht vom Bot existiert
    existing = None
    async for msg in channel.history(limit=50):
        if msg.author == bot.user and msg.embeds:
            if "Verifizierung" in (msg.embeds[0].title or ""):
                existing = msg
                break

    if existing:
        verify_message_id = existing.id
        print(f"ℹ️  Bestehende Verify-Nachricht gefunden (ID: {existing.id})")
    else:
        sent = await send_verify_embed(channel)
        verify_message_id = sent.id
        print(f"✅ Neue Verify-Nachricht gesendet (ID: {sent.id})")


# ===== HELPERS =====
def emoji_matches(emoji) -> bool:
    if isinstance(emoji, str):
        return emoji == VERIFY_EMOJI
    if emoji.id:
        return str(emoji) == VERIFY_EMOJI or f"<:{emoji.name}:{emoji.id}>" == VERIFY_EMOJI
    return emoji.name == VERIFY_EMOJI


def should_handle(payload: discord.RawReactionActionEvent) -> bool:
    if VERIFY_CHANNEL and str(payload.channel_id) != VERIFY_CHANNEL:
        return False
    if verify_message_id and payload.message_id != verify_message_id:
        return False
    return True


# ===== REACTION ADD =====
@bot.event
async def on_raw_reaction_add(payload: discord.RawReactionActionEvent):
    if payload.user_id == bot.user.id:
        return
    if not emoji_matches(payload.emoji):
        return
    if not should_handle(payload):
        return

    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return

    try:
        member = await guild.fetch_member(payload.user_id)
    except discord.NotFound:
        print(f"⚠️  Member {payload.user_id} nicht gefunden.")
        return

    role = guild.get_role(ROLE_ID)
    if not role:
        print(f"❌ Rolle {ROLE_ID} nicht gefunden!")
        return

    if role in member.roles:
        return

    try:
        await member.add_roles(role, reason="Magga Verify Bot")
        print(f"✅ Rolle vergeben an: {member} ({member.id})")
    except discord.Forbidden:
        print("❌ Keine Berechtigung! Bot-Rolle über Verified-Rolle setzen.")
        return
    except discord.HTTPException as e:
        print(f"❌ Fehler: {e}")
        return

    try:
        await member.send(
            "👋 Willkommen in der **Magga Community**!\n"
            "Du wurdest erfolgreich verifiziert und hast jetzt vollen Zugang zum Server. 🎉"
        )
    except discord.Forbidden:
        pass


# ===== REACTION REMOVE =====
@bot.event
async def on_raw_reaction_remove(payload: discord.RawReactionActionEvent):
    if payload.user_id == bot.user.id:
        return
    if not emoji_matches(payload.emoji):
        return
    if not should_handle(payload):
        return

    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return

    try:
        member = await guild.fetch_member(payload.user_id)
    except discord.NotFound:
        return

    role = guild.get_role(ROLE_ID)
    if not role or role not in member.roles:
        return

    try:
        await member.remove_roles(role, reason="Magga Verify Bot - Reaction entfernt")
        print(f"🗑️  Rolle entzogen bei: {member} ({member.id})")
    except (discord.Forbidden, discord.HTTPException) as e:
        print(f"❌ Fehler beim Rollenentziehen: {e}")


# ===== START =====
if __name__ == "__main__":
    if not BOT_TOKEN:
        raise ValueError("❌ BOT_TOKEN fehlt! Bitte in Railway Variables setzen.")
    bot.run(BOT_TOKEN)
