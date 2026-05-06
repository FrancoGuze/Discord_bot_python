import logging
from dotenv import load_dotenv
import os
import discord
from discord.ext import commands
# from features.ruleta import 
load_dotenv()

TOKEN = os.getenv("DS_TOKEN")
if not TOKEN:
    raise ValueError("🚨 ERROR FATAL: No se encontró la variable 'DS_TOKEN' en el archivo .env")

raw_guild_id = os.getenv("DS_GUILD")
if not raw_guild_id:
    raise ValueError("🚨 ERROR FATAL: No se encontró la variable 'DS_GUILD' en el archivo .env")

try:
    GUILD_ID = discord.Object(id=int(raw_guild_id))
except ValueError:
    raise ValueError(f"🚨 ERROR FATAL: 'DS_GUILD' ({raw_guild_id}) debe ser un número entero válido")

PREFIX = '!'


class CustomBot(commands.Bot):
    def __init__(self):
        intents= discord.Intents.default()        
        intents.message_content = True
        intents.guilds = True
        # discord.app_commands.CommandTree()
        super().__init__(command_prefix=commands.when_mentioned_or(PREFIX), intents=intents,activity=discord.Game("Si a todo"))

    async def setup_hook(self):
        try:
            await self.load_extension("cogs.ofertas")
            await self.load_extension("cogs.ruleta")
            await self.load_extension("cogs.music")

            # === SINCRONIZACIÓN DE COMANDOS ===
            # Sincronización Global: Aplica a todos los servidores donde esté el bot.
            commands = await self.tree.sync()
            print(f"Sincronizados {len(commands)} comandos de forma global.")

            # TIP DE ARQUITECTURA: 
            # La sincronización global a veces tarda hasta 1 hora en refrescarse en los clientes de Discord (caché).
            # Si estás modeando un comando y querés verlo ya, comentá lo de arriba y usá la sincro por Guild:
            # self.tree.copy_global_to(guild=GUILD_ID)
            # await self.tree.sync(guild=GUILD_ID)
        except Exception as e:
            print(f"\nError in sync: {e}")


bot = CustomBot()


@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user}")

bot.run(TOKEN)
