from random import randint

import discord
from discord import activity, app_commands, Interaction
from discord.ext import commands

class Ruleta(commands.Cog):
    def __init__(self,bot: commands.Bot):
        self.bot = bot
        self.roulette_list = []
    
 
    @commands.Cog.listener()
    async def on_ready(self):
        print("The Roulette Cog is up!")
        print(f"Ruleta cog commands: {len(self.__cog_app_commands__)}")
        # await self.bot.change_presence(activity=discord.Game("Online perro"))
    
    
    # Este de aca es un comando que utiliza el prefijo, no un slash_command
    # @commands.command()
    # async def hello_roulette(self,user_input:str):
    #     """ Spin the roulette! """
    #     print(f"The user wants to spin these elements: {user_input}")



    # @app_commands.command(
    # name="slash_test",
    # description="Comando de prueba")
    # @app_commands.describe(user_input="Texto para probar el comando")
    # async def slash_test(self,interaction:Interaction, user_input:str):
    #     print("[COMAND] slash_test executed")
    #     if user_input == "":
    #         await interaction.response.send_message("Hola! Parece que no pasate ningun parametro...")
    #     else:
    #         await interaction.response.send_message(f"Hola! Te devuelvo los parametros que pasaste: {user_input} y el guild_id: {interaction.guild.id}")

    @app_commands.command(name="ver_lista", description="Devuelve el listado actual que de la ruleta"
    )
    async def listar_ruleta(self,interaction:Interaction):
        if not self.roulette_list:
            await interaction.response.send_message("Lista vacia. Usa /agregar_a_lista para sumar items a la ruleta")
        else:
            await interaction.response.send_message("\n".join(f"{i}. {item}" for i,item in enumerate(self.roulette_list,start=1)))


    @app_commands.command(name="agregar_a_lista", description="Suma un item individual a la lista de la ruleta")
    @app_commands.describe(item="Agrega un texto para sumar al listado de la ruleta. Para sumar varios items a la vez, hacer una lista separada por comas")
    async def agregar_a_lista(self,interaction:Interaction,item:str):

        parsed_text=item.strip()

        if item.strip() == "":
            await interaction.response.send_message("Parece que no es un valor válido...")
        elif ',' in item:
            item_list=item.split(',')
            cleaned_list = [item.strip() for item in item_list]
            print(cleaned_list)
            self.roulette_list.extend(cleaned_list)
            await interaction.response.send_message(f"Se sumaron {len(cleaned_list)} a la lista!")
        else:
            self.roulette_list.append(item)
        
            await interaction.response.send_message(f"Se sumo un item a la lista!")
            return
    
    @app_commands.command(name="girar_ruleta", description="Usa este comando para girar la ruleta!")
    @app_commands.describe(mantener_lista="Parámetro utilizado para mantener la lista de la ruleta (Acepta 1, si, true)")
    async def girar_ruleta(self,interaction:Interaction,mantener_lista:str="false"):
        if len(self.roulette_list) == 0:
            await interaction.response.send_message("Parece que la lista de la ruleta esta vacia...")
            return
        mantener_lower = mantener_lista.lower()
        true_opts=["1",'si','true']
        numero_random=randint(0,(len(self.roulette_list)-1))
        print(numero_random,self.roulette_list[numero_random],mantener_lista)
        ganador=self.roulette_list[numero_random]
        # self.roulette_list[randint(0,len(self.roulette_list))]
        await interaction.response.send_message(f"🥁 🥁 🥁  El ganador es de esta vuelta es... 🥁 🥁 🥁\n\n                                        ¡¡¡{ganador}!!!\n")
        if mantener_lower != "" and mantener_lista in true_opts:
            return
        else:
            self.roulette_list = []
            return



async def setup(bot:commands.Bot):
    print("Ruleta cog setup")
    await bot.add_cog(Ruleta(bot))
