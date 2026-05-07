from discord import Interaction, app_commands
from discord.ext import commands

from features.offers.constants import NO_GAMES_FOUND
from features.offers.core.use_cases import get_stores_map_use_case, search_games_use_case
from features.offers.types import OffersState
from features.offers.ui.commands import search_games_with_select
from features.offers.ui.presenters import format_games_search_result
from shared.discord.responders import send_interaction_message

class Offers(commands.Cog):
    def __init__(self,bot:commands.Bot):
        self.bot = bot
        self.state = OffersState()

    async def _load_stores_on_startup(self):
        stores_map = await get_stores_map_use_case(active_only=False)
        if stores_map is None:
            print("[Offers] No se pudieron cargar stores en startup")
            return

        self.state.stores = stores_map
        
        # Loguear stores cargados
        print(f"[Offers] Stores cargados: {len(self.state.stores)}")
        print("[Offers] Stores map:")
        # for store_id, store_name in self.state.stores.items():
        #     print(f"  {store_id}: {store_name}")
    
    @commands.Cog.listener()
    async def on_ready(self):
        print("Offers cog is up!")
        print(f"Offers cog command: {len(self.__cog_app_commands__)}")
        if not self.state.stores:
            await self._load_stores_on_startup()
    
    # @app_commands.command(name="offers_search",description="Busca ofertas o juegos en CheapShark")
    # @app_commands.describe(title="Título del juego a buscar")
    # @app_commands.describe(mode="Modo: 'offers' (default) o 'games'")
    # @app_commands.describe(limit="Cantidad de resultados (default: 5)")
    # async def search_offers_games(self,interaction:Interaction,title:str,mode:Literal["offers","games"]="offers",limit:int=5):
    #     await use_fetch_offers_games(self,interaction,title,mode,limit)
    
    @app_commands.command(name="games_search",description="Busca juegos por título")
    @app_commands.describe(title="Título del juego a buscar")
    @app_commands.describe(limit="Cantidad de resultados (default: 5)")
    async def search_games(self, interaction: Interaction, title: str, limit: int = 5):
        # Llamar al use case
        result = await search_games_use_case(title=title, limit=limit)
        
        if result is None:
            await send_interaction_message(interaction, NO_GAMES_FOUND)
            return
        
        # Mostrar resultados simples
        formatted = format_games_search_result(result)
        
        await send_interaction_message(interaction, formatted)
    
    # ETAPA 5 — Buscar juegos con Select
    @app_commands.command(name="games_prices",description="Busca juegos y muestra precios por tienda")
    @app_commands.describe(title="Título del juego a buscar")
    @app_commands.describe(limit="Cantidad de resultados (default: 5)")
    async def search_games_prices(self, interaction: Interaction, title: str, limit: int = 5):
        await search_games_with_select(self, interaction, title, limit)


async def setup(bot: commands.Bot):
    print("Offers cog setup")
    await bot.add_cog(Offers(bot))
