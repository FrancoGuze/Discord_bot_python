import logging
from dotenv import load_dotenv
import os
import discord
from discord.ext import commands
# from features.ruleta import 
load_dotenv()
TOKEN= os.getenv("DS_TOKEN")

PREFIX='!'
GUILD_ID= discord.Object(id=int(os.getenv("DS_GUILD")))


class CustomBot(commands.Bot):
    def __init__(self):
        intents= discord.Intents.default()        
        intents.message_content = True
        intents.guilds = True
        # discord.app_commands.CommandTree()
        super().__init__(command_prefix=commands.when_mentioned_or(PREFIX), intents=intents,activity=discord.Game("Confio"))

    async def setup_hook(self):
        try:
            await self.load_extension("cogs.ofertas")
            await self.load_extension("cogs.ruleta")
            await self.load_extension("cogs.music")

            # self.tree.clear_commands(guild=GUILD_ID)  # Usar en momentos importantes y luego de usar comentar. Elimina todos los comandos del bot para un servidor especifico
            self.tree.copy_global_to(guild=GUILD_ID)
            commands = await self.tree.sync(guild=GUILD_ID)
            print(f"Synced {len(commands)} commands to guild {GUILD_ID.id}")
            # self.tree.clear_commands(guild=None)    # Usar en momentos importantes y luego de usar comentar. Elimina todos los comandos del bot de forma global (todos los servidores en los que este)
            # await self.tree.sync() # Usar para aplicar commands de forma global / para produccion
        except Exception as e:
            print(f"\nError in sync: {e}")


bot = CustomBot()


@bot.event
async def on_ready():
    print(f"Bot conectado como {bot.user}")

bot.run(TOKEN)
