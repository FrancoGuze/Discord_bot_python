from discord import Interaction, app_commands
from discord.ext import commands

from features.roulette.types import RouletteState
from .core.spin import SpinService
from .ui import commands as roulette_commands


class Roulette(commands.Cog):
    def __init__(self,bot:commands.Bot):
        self.bot = bot
        self.state = RouletteState()
        self.spin_service = SpinService(state=self.state)

    @commands.Cog.listener()
    async def on_ready(self):
        print("Roulette cog is up!")
        print(f"Roulette cog commmands: {len(self.__cog_app_commands__)}")

    @app_commands.command(name="ruleta_agregar_lista",description="Agrega elementos a la lista de la ruleta! Puedes agregar varios separandolos con una coma")
    @app_commands.describe(items_list="items para agregar en la lista. Puedes agregar varios a la vez si los separas usando comas")
    async def add_to_roulette(self,interaction:Interaction,items_list:str):
        await roulette_commands.add_roulette_list(self,interaction,items_list)

    @app_commands.command(name="ruleta_quitar_de_lista",description="Elimina elementos de la lista de la ruleta")
    async def remove_from_roulette(self,interaction:Interaction):
        await roulette_commands.remove_from_roulette_list(self,interaction)

    @app_commands.command(name="ruleta_ver_lista", description="Muestra la lista actual de la ruleta")
    async def see_roulette_list(self, interaction: Interaction):
        await roulette_commands.see_roulette_list(self, interaction)

    @app_commands.command(name="ruleta_girar", description="Gira la ruleta y elige un ganador")
    @app_commands.describe(keep_list="Si es true, mantiene la lista después del giro")
    async def spin_roulette(self, interaction: Interaction, keep_list: bool = False):
        await roulette_commands.spin_roulette(self, interaction, keep_list)

async def setup(bot:commands.Bot):
    print("Roulette cog setup")
    await bot.add_cog(Roulette(bot))
