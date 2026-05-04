
import asyncio
from cProfile import label
from code import interact
import random
from sre_parse import SUCCESS
from turtle import title
from attr.validators import instance_of
from discord.ext.commands.converter import UserConverter
from discord.ui import View, Select
from discord import Interaction, SelectOption

import discord
from discord import activity, app_commands, Interaction
from discord.ext import commands

import uuid

import  yt_dlp

## Custom Types
from typing import TypedDict

class MusicData(TypedDict):
    internal_id: uuid.UUID
    title: str
    url: str
    uploader: str
    view_count: int

class IsUserInVc(TypedDict):
    user_in_vc:bool
    channel:discord.guild.VocalGuildChannel|None

class IsBotInVc(TypedDict):
    bot_in_vc:bool
    channel:discord.guild.VocalGuildChannel|None

class NextSongInQueue(TypedDict):
    internal_id:str
    url:str
## Music Cog class
class Music(commands.Cog):
    def __init__(self,bot:commands.Bot):
        self.bot = bot
        self.yt_multi_opts = {
            "quiet": True,
            "noplaylist": True,
            # "format": "bestaudio/best",
            # "ignoreerrors": True,
            # "nocheckcertificate": True,
            # "extractor_retries": 3,
            "extract_flat":True,
            # "js_runtimes": {"node": {"path": "/usr/bin/node"}},
            # "remote_components": {"ejs:github"},  # descarga los scripts necesarios

            # "cookiesfrombrowser": ("brave",),  
        }
        self.yt_single_opts = {
            "format": "bestaudio[ext=webm]/bestaudio/best",
            "quiet": True,
            "noplaylist": True,
            "retries": 3,
            "fragment_retries": 3,
            "http_headers": {
                "User-Agent": "Mozilla/5.0"
            },
            "js_runtimes": {"node": {"path": "/usr/bin/node"}},
            "cookiesfrombrowser": ("brave",),
        }


        self.main_queue = []
        self.queue = [] # Y aqui la cola de reproduccion
        self.current_index = 0
        self.loop = False
        self.shuffle = False

        self.next_song_in_queue: NextSongInQueue | None = None



        self.player_message : discord.Message | None = None
        self.player_channel = None
## Event Listeners
    @commands.Cog.listener()
    async def on_ready(self,interaction:Interaction):
        print("Music cog is up!")
        print(f"Music cog commmands: {len(self.__cog_app_commands__)}")
        self.player_channel = interaction.channel

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        vc :discord.VoiceClient= member.guild.voice_client

        if not vc:
            return
        if member==self.bot.user:
            print(self.bot.user)
            return
        print(self.bot.user.name)

        miembros_activos = []
        for person in vc.channel.members:
            if not person.bot:
                miembros_activos.append(person.name)           

        print("miembros activos post bucle: ",len(miembros_activos))
        print(f"{member.name} cambió su estado de voz")
        print(f"Antes: {before.channel}")
        print(f"Después: {after.channel}")

    """
    
    --------------------------------------------------          Auxiliar functions        --------------------------------------------------
    
    """
## Aux functions (Validate user in voice chat, bot in voice chat and move/add bot to voice chats)
    def is_user_in_vc(self,interaction:Interaction)->IsUserInVc:
        print("[IS_USER_IN_VC] Function init")
        if not interaction.user.voice or not interaction.user.voice.channel:
            print("[IS_USER_IN_VC] User isnt in a voice chat")
            return {"user_in_vc":False,"channel":None}
        else:
            channel = interaction.user.voice.channel
            print(f"[IS_USER_IN_VC] User is in voice chat {channel}")
            return {"user_in_vc":True,"channel":channel}

    def is_bot_in_vc(self,interaction:Interaction) -> IsBotInVc:
        print("[BOT_IN_VC] Function init")
        # vc:discord.VoiceClient = interaction.guild.voice_client
        if not interaction.guild.voice_client:
            print("[BOT_IN_VC] The bot isnt in a voice chat")
            return {"bot_in_vc":False,"channel":None}
        else:
            vc:discord.VoiceClient = interaction.guild.voice_client
            print(f"[BOT_IN_VC] Bot is inside {vc.channel}")
            return {"bot_in_vc":True,"channel":vc.channel}

    async def add_move_bot(self, channel: discord.guild.VocalGuildChannel,vc: discord.VoiceClient | None=None) -> discord.VoiceClient:
        print("[ADD_TO_VOICECHAT] Function init")
        if not vc:
            print("[ADD_TO_VOICECHAT] There isnt a Voice Client active, connecting to passed channel")
            vc = await channel.connect()
            return vc
        if vc.channel.id == channel.id:
            print("[ADD_TO_VOICECHAT] Voice Client is already in the specified channel. Avoiding changes")
            return vc
        else:
            try:
                print("[ADD_TO_VOICECHAT] Voice Client found, moving bot to new channel")
                await vc.move_to(channel)
                return vc
            except Exception as e:
                print(f"[ADD_TO_VOICECHAT/ERROR] Error log: {e}")
                return vc
##Podemos mejorar esta funcion
    async def remove_bot(self,interaction:Interaction,vc: discord.VoiceClient | None=None): 
        if not vc:
            print("[REMOVE_BOT] VoiceClient Prop came as null")
            vc = interaction.guild.voice_client
            if not vc:
                print("[REMOVE_BOT] VoiceClient from interaction came as falsy")
                return
            else:
                print("[REMOVE_BOT] VoiceClient found from interaction prop, removing")
                await vc.disconnect()
                return
        else:
            print("[REMOVE_BOT] VoiceClient found, bot is begin disconnected")
            await vc.disconnect()
            return

## Playlist managment functions
    @app_commands.command(name="playlist",description="Ver la playlist actual")
    async def see_playlist(self, interaction:Interaction):
        print(f"[SEE_PLAYLIST] Queue: {self.queue}")
        if not self.queue :
            await interaction.response.send_message(f"La playlist esta vacia. Usa el comando add_to_playlist para agregar canciones!")
        else:
            msg = "\n".join(
                f"{i}. {video['uploader']} - {video['title']}"
                for i, video in enumerate(self.queue, start=1)
            )
            await interaction.response.send_message(msg)

    
    @app_commands.command(name="add_to_playlist",description="Ingresa un nombre y selecciona la opcion que prefieras")
    async def search_and_add(self,interaction:Interaction,music:str):
        await interaction.response.defer()
        def search_yt(search:str):
            with yt_dlp.YoutubeDL(self.yt_multi_opts) as ylp:
                return ylp.extract_info(f"ytsearch4:{search}",download=False)
        search_res = await asyncio.to_thread(search_yt, music)
        search_entries = [e for e in search_res.get("entries",[])if e]
        if not search_entries:
            await interaction.followup.send("No se encontraron resultados. Intenta con otra búsqueda.")
            return
        search_list = [{"internal_id":uuid.uuid4(),"title":video['title'][:99],"url":f"https://www.youtube.com/watch?v={video['id']}","uploader":video["uploader"],"view_count":video['view_count'],"id":video['id'] } for video in search_entries]
        search_list.sort(key=lambda x:x['view_count'] or 0,reverse=True)
        
        # Creamos la clase MusicView, la cual genera la interfaz UI con el select para elegir las canciones
        view = OptionsMusicView(options_list=search_list,cog=self,add=True)

        await interaction.followup.send(
            "Selecciona una canción:",
            view=view
        )
    
    @app_commands.command(name="remove_song",description="Elimina una cancion de la playlist")
    async def remove_song(self,interaction:Interaction):
        await interaction.response.defer()

        delete_options = self.main_queue.copy()
        view = OptionsMusicView(options_list=delete_options,cog=self,add=False)
        await interaction.followup.send(
            "Selecciona una cancion para eliminar",
            view=view
            )

    async def add_to_playlist(self,music_data:MusicData):
        print(f"[ADD_TO_PLAYLIST] Function init")
        required = ["internal_id", "title", "uploader", "url"]

        if not music_data or not all(k in music_data for k in required):
            print('[ADD_TO_PLAYLIST/Error] Error con los datos de la cancion')
            print(f'[ADD_TO_PLAYLIST/Error] Error log: {music_data}')
            return False
        else:
            
            self.main_queue.append(music_data)
            if self.shuffle:
                if len(self.queue) <=0:
                    self.queue.append(music_data)
                else:
                    pos = random.randint(self.current_index +1,len(self.queue))
                    self.queue.insert(pos,music_data)
            else:
                self.queue.append(music_data)
            print(f"[ADD_TO_PLAYLIST] updated queue: {self.queue}")
            return True

    async def remove_from_playlist(self, song_id: uuid.UUID, vc: discord.VoiceClient | None):
        print("[REMOVE_FROM_PLAYLIST] Init")

        # 1. guardar canción actual
        current_song_id = None
        if self.queue and 0 <= self.current_index < len(self.queue):
            current_song_id = self.queue[self.current_index]["internal_id"]

        # 2. eliminar de main_queue
        original_length = len(self.main_queue)

        self.main_queue = [
            song for song in self.main_queue
            if song["internal_id"] != song_id
        ]

        if len(self.main_queue) == original_length:
            print("[REMOVE_FROM_PLAYLIST] Song not found")
            return False

        # 3. rebuild
        self.rebuild_queue(self.shuffle, reset_index=False)

        # 4. recalcular índice
        if current_song_id:
            for i, song in enumerate(self.queue):
                if song["internal_id"] == current_song_id:
                    self.current_index = i
                    break
            else:
                print("[REMOVE_FROM_PLAYLIST] Current song was removed")
                if vc:
                    vc.stop()

        # 5. edge case: lista vacía / ajustar índice
        if self.queue:
            self.current_index = min(self.current_index, len(self.queue) - 1)
        else:
            self.current_index = 0

        return True
    """

    FUNCIONES AUXILIARES DEL BOT DE MUSICA

    """
    def validate_interaction(self, interaction: Interaction):
        vc = interaction.guild.voice_client
        bot_check = self.is_bot_in_vc(interaction)
        user_check = self.is_user_in_vc(interaction)

        if not user_check["user_in_vc"]:
            return False, "Debes estar en un canal de voz"

        if not vc or not bot_check["bot_in_vc"]:
            return False, "El bot no está activo"

        if user_check["channel"].id != bot_check["channel"].id:
            return False, "Debes estar en el mismo canal que el bot"

        return True, vc
    def get_audio_url(self,audio_url:str)-> str|None:
        try:
            with yt_dlp.YoutubeDL(self.yt_single_opts) as ylp:
                stream = ylp.extract_info(audio_url,download=False)
                return stream.get("url")
        except Exception as e:
            print(f"[GET_AUDIO_URL/ERROR] Error log: {e}")
            return None
    

    def get_audio_track(self, audio_url:str):
        if not audio_url.strip():
            print("[UTIL/GET_AUDIO_TRACK] audio_url is falsy")
            return None
        source = discord.FFmpegOpusAudio(
                    audio_url,
                    before_options=(
                        "-reconnect 1 "
                        "-reconnect_streamed 1 "
                        "-reconnect_delay_max 5"
                    ),
                    options="-vn -bufsize 64k"
                                )
        print(f"[UTIL/GET_AUDIO_TRACK] Source: {source}")
        return source

    
    async def preload(self,current_index:int):
        print("[PRELOAD] Init")
        if current_index + 1 < len(self.queue):
            preload_song:MusicData = self.queue[current_index + 1]
            preload_url = await asyncio.to_thread(self.get_audio_url,preload_song.get('url'))
            self.next_song_in_queue = {"internal_id":preload_song.get("internal_id"),"url":preload_url}
            print(f"[PRELOAD] Song url preload done. Result {self.next_song_in_queue}")
        elif self.loop and current_index + 1 >= len(self.queue):
            preload_song:MusicData = self.queue[0]
            preload_url = await asyncio.to_thread(self.get_audio_url,preload_song.get('url'))
            self.next_song_in_queue = {"internal_id":preload_song.get("internal_id"),"url":preload_url}
            print(f"[PRELOAD] Song url preload done. Result {self.next_song_in_queue}")
        return  

    """

    FUNCIONES AUXILIARES DEL BOT DE MUSICA

    """

    """
    
    CONTROL DEL BOT DE MUSICA
    
    """
    

    @app_commands.command(name="remove_music_bot", description="Quita al bot del chat de voz")
    async def remove_bot_from_vc(self,interaction:Interaction):
        vc = interaction.guild.voice_client
        await self.remove_bot(vc=vc,interaction=interaction)
        self.queue = []
        self.current_index =0
        self.next_song_in_queue = None
        await interaction.response.send_message("Se quito el bot del canal de voz")

    @app_commands.command(name="start_music")
    async def start_music(self,interaction:Interaction):
        print("[START_MUSIC] Init")
        vc = interaction.guild.voice_client
        bot_check = self.is_bot_in_vc(interaction)
        user_check = self.is_user_in_vc(interaction)
        
        if not user_check['user_in_vc']:
            await interaction.response.send_message("Tienes que estar dentro de un canal de voz para poder iniciar el bot")
            return
        if not vc and user_check["user_in_vc"] and not bot_check['bot_in_vc']:
            vc = await self.add_move_bot(user_check["channel"])
            await interaction.response.send_message(f"El bot entro al canal")

        if vc:
            await self.play_current(vc)
            await interaction.response.send_message(f"Se movio el bot al canal")
    
    @app_commands.command(name='skip_song')
    async def skip_song(self,interaction:Interaction):
        print("[SKIP_SONG] Init")
        await interaction.response.defer()

        vc = interaction.guild.voice_client

        bot_check = self.is_bot_in_vc(interaction)
        user_check = self.is_user_in_vc(interaction)

        if not user_check['user_in_vc']:
                await interaction.followup.send("Tienes que estar dentro de un canal de voz para poder controlar el bot")
                return
        if (vc 
            and bot_check['bot_in_vc']
            and user_check['channel'].id == bot_check["channel"].id):

            await self.play_next(vc)

            await interaction.followup.send(f"Se avanzo en la lista")
        else:            
            await interaction.followup.send(f"Parece que hubo un error al avanar de cancion!")

    @app_commands.command(name='prev_song')
    async def prev_song(self,interaction:Interaction):
        print("[PREV_SONG] Init")
        await interaction.response.defer()

        vc = interaction.guild.voice_client

        bot_check = self.is_bot_in_vc(interaction)
        user_check = self.is_user_in_vc(interaction)
        
        if not user_check['user_in_vc']:
                await interaction.followup.send("Tienes que estar dentro de un canal de voz para poder controlar el bot")
                return
        if (vc 
            and bot_check['bot_in_vc'] 
            and user_check['channel'].id == bot_check["channel"].id):
            await self.play_prev(vc)
           
            await interaction.followup.send(f"Se retrocedio en la lista")
        else:
            await interaction.followup.send(f"Parece que hubo un error al retroceder de cancion!")
    
    @app_commands.command(name="loop_queue",description="Funcion para alternar entre el modo bucle y estandar")
    @app_commands.describe(set_loop_state="Activar o desactivar el modo bucle")
    async def alternate_loop(self,interaction:Interaction, set_loop_state:bool):
        print(f"[ALTERNATE_LOOP] Init. Loop flag status: {self.loop} | set_loop_state : {set_loop_state}")
        
        if set_loop_state:
            self.loop = True
            await interaction.response.send_message("Se activo el modo bucle!")
        else:
            self.loop = False
            await interaction.response.send_message("Se desactivo el modo bucle!")
        print(f"[ALTERNATE_LOOP] Init. Loop flag status: {self.loop} | set_loop_state : {set_loop_state}")
    
    @app_commands.command(name="shuffle_queue",description="Funcion para alternar entre modo aleatorio y estandar")
    @app_commands.describe(set_shuffle_state="Activar o desactivar el modo aleatorio")
    async def alternate_shuffle(self,interaction:Interaction,set_shuffle_state:bool):
        print(f"[ALTERNATE_SHUFFLE] Init. Shuffle flag status: {self.shuffle} | set_shuffle_state : {set_shuffle_state}")
        
        if set_shuffle_state:
            self.shuffle = True
            self.rebuild_queue(do_shuffle=True)
            await interaction.response.send_message("Se activo el modo aleatorio!")
        else:
            self.shuffle = False
            self.rebuild_queue(do_shuffle=False)
            await interaction.response.send_message("Se desactivo el modo aleatorio!")
        print(f"[ALTERNATE_SHUFFLE] Init. Shuffle flag status: {self.shuffle} | set_shuffle_state : {set_shuffle_state}")       

    @app_commands.command(name="pause_resume_song")
    async def alternate_song(self, interaction:Interaction):
        print("[ALTERNATE_SONG] Init")
        vc = interaction.guild.voice_client
        bot_check = self.is_bot_in_vc(interaction)
        user_check = self.is_user_in_vc(interaction)

        if not user_check['user_in_vc']:
            await interaction.response.send_message("Tienes que estar dentro de un canal de voz para poder controlar el bot")
            return
        if not vc and user_check["user_in_vc"] and not bot_check['bot_in_vc']:
            await interaction.response.send_message(f"Parece que el bot no esta activo...")

        if vc and user_check['user_in_vc']: 
            result = self.pause_resume_song(vc)
            await interaction.response.send_message(f"Cancion {result}")

    async def play_current(self,vc:discord.VoiceClient):
        
        if not self.queue:
            print("[PLAY_CURRENT] Empty queue")
            return
            
        if self.current_index >= len(self.queue):
            print("[PLAY_CURRENT] End of queue")
            if self.loop:
                self.current_index = 0
            else:
                return
           
        print(f"[PLAY_CURRENT] current_index={self.current_index}")

        current_song:MusicData = self.queue[self.current_index]
        if not current_song.get('url'):
            print("[PLAY_CURRENT] Couldn't get the song url")
            await self.play_next(vc)
            return

        if (self.next_song_in_queue and
            self.next_song_in_queue['internal_id'] == current_song["internal_id"] 
            and self.next_song_in_queue.get("url")):
            print("[PLAY_CURRENT] Se encontro data en cache!")
            audio_url = self.next_song_in_queue.get("url")
            self.next_song_in_queue = None
        else:
            print("[PLAY_CURRENT] No habia data en cache, siguiendo flujo normal")
            audio_url = await asyncio.to_thread(self.get_audio_url,current_song.get("url"))

        if not audio_url:
            print("[PLAY_CURRENT] The value of audio_url is falsy")
            await self.play_next(vc) 
            return

        source = self.get_audio_track(audio_url)

        if not source:
            print("[PLAY_CURRENT] The value of source is falsy")
            await self.play_next(vc)
            return

        ## Llamamos al preload para cargar el stream de audio de la siguiente cancion y guardarlo en estado
        asyncio.create_task(self.preload(self.current_index))

        def after(error):
            if error:
                print(f"[PLAY_CURRENT/AFTER/ERROR] Error log: {error}")
                return
            future = asyncio.run_coroutine_threadsafe(self._after_play(vc),self.bot.loop)

            try:
                future.result()
            except Exception as e:
                print(f"[PLAY_CURRENT/AFTER/ERROR] Error log: {e} ")
                return
        if vc.is_playing() or vc.is_paused():
            vc.stop()
        # channel = vc.channel.guild.system_channel  # o interaction.channel si lo tenés guardado

        if channel:
            embed = self.build_player_embed()
            view = PlayerView(self)

            if self.player_message:
                await self.player_message.edit(embed=embed, view=view)
            else:
                self.player_message = await channel.send(embed=embed, view=view)
        vc.play(source,after=after)

    async def _after_play(self,vc:discord.VoiceClient):
        print("[AFTER_PLAY] Init")
        print(f"[AFTER_PLAY] CurrentIndex {self.current_index}")

        if not vc or not vc.is_connected():
            print("[AFTER_PLAY] VC not connected, aborting")
            return
         # loop
        if self.current_index >= len(self.queue):
            
            if self.loop and self.queue:
                self.current_index = 0
            else:
                print("[AFTER_PLAY] End of queue")
                return
        self.current_index += 1
        await self.play_current(vc)
    
    async def play_next(self,vc:discord.VoiceClient):
        print(f"[PLAY_NEXT] Init")
        
        if not vc:
            return

        if vc.is_playing() or vc.is_paused():
            vc.stop()
        else:
            print(f"[PLAY_NEXT] Nothing playing. Attemping re-running play_current ")
        
        print(f"[PLAY_NEXT] index={self.current_index}, queue_length={len(self.queue)}")

    async def play_prev(self,vc:discord.VoiceClient):
        print(f"[PLAY_PREV] Init")
         
        self.current_index = max(self.current_index -2, -1)
        print(f"[PLAY_PREV] index={self.current_index}, queue_length={len(self.queue)}")

        if vc.is_playing() or vc.is_paused():
            vc.stop()
        else:
            print(f"[PLAY_PREV] Nothing playing. Attemping re-running play_current ")


        
    def pause_resume_song(self,vc:discord.VoiceClient):
        print("[PAUSE_RESUME_SONG] Init")
        if not vc:
            print("[PAUSE_RESUME_SONG] VC not found")
            return
        if not vc.is_connected():
            print("[PAUSE_RESUME_SONG] VC isnt connected?")
        if vc.is_playing():
            vc.pause()
            return "pausada"
        if vc.is_paused():
            vc.resume()
            return "reanudada"

    def rebuild_queue(self,do_shuffle:bool,reset_index:bool = False):
        if not self.main_queue:
            print(f"[REBUILD_QUEUE] Queue is falsy")
            return
        if self.main_queue and do_shuffle:
            print("[REBUILD_QUEUE] Shuffling queue")
            self.queue = random.sample(self.main_queue,len(self.main_queue))
            if reset_index:
                self.current_index = 0
        if self.main_queue and not do_shuffle:
            print("[REBUILD_QUEUE] Normalizing queue")
            self.queue = self.main_queue.copy()
            if reset_index:
                self.current_index = 0

    def build_player_embed(self):
        if not self.queue:
            return discord.Embed(
                title="No hay canciones en la playlist",
                color=discord.Color.red()
            )

        song = self.queue[self.current_index]

        embed = discord.Embed(
            title=song.get("title", "Unknown"),
            description=f"👤 {song.get('uploader', 'Unknown')}",
            color=discord.Color.green()
        )

        thumbnail = f"https://img.youtube.com/vi/{song.get('id')}/hqdefault.jpg"
        embed.set_thumbnail(url=thumbnail)

        embed.set_footer(
            text=f"Canción {self.current_index + 1} de {len(self.queue)}"
        )

        return embed   


"""

---------------------------------------------------------------------------------------------------------------------------------------------------------------
------------------------------------------------------                    PARTE DE UI                    ------------------------------------------------------ 
---------------------------------------------------------------------------------------------------------------------------------------------------------------

"""

# Clase del componente select. Se le pasa de la cual se encarga de renderizar. 
class MusicSelect(Select):
    def __init__(self, search_list:list[MusicData],cog:Music):
        self.search_list = search_list
        self.cog = cog

        options = [
            SelectOption(
                label=video['title'][:100],
                description=video['uploader'][:100],
                value=str(i)
            )
            for i, video in enumerate(search_list[:25])
        ]

        super().__init__(
            placeholder="Selecciona una canción...",
            min_values=1,
            max_values=1,
            options=options
        )


    # Esta funcion se ejecuta cuando el usuario elige una opcion o cuando se acaba el tiempo. Al elegir la opcion, devuelve una respuesta
    async def callback(self, interaction: Interaction):
        index = int(self.values[0])
        selected = self.search_list[index]
        print(selected)
        success = await self.cog.add_to_playlist(selected)
        if not success: 
            await interaction.response.send_message("Hubo un problema al agregar la cancion en la playlist...")
        else:
            await interaction.response.send_message(f"**{selected['title']}** fue agregada a la playlist")

class OptionsList(discord.ui.Select):
    def __init__(self,options_list,cog:Music,add:bool):
        self.raw_list = options_list
        self.cog = cog
        self.add = add

        parsed_options_list = [SelectOption(label=song.get('title',"unknown"),value=str(i),description=song.get('uploader',"default")) for i,song in enumerate(options_list,start=0)]

        super().__init__(placeholder="Elije una de las canciones diponibles",min_values=1,max_values=1,options=parsed_options_list)

    async def callback(self, interaction: Interaction):
        print(f'[OPTIONS_LIST/CALLBACK] Init')
        index = int(self.values[0])
        if index < 0 or index >= len(self.raw_list):
            print(f'[OPTIONS_LIST/CALLBACK] indice invalido: {index}')
            return
        if self.add:
            music_data = self.raw_list[index]
            print(f"[OPTIONS_LIST/ADD] Song to add: {music_data}")
            succeess = await self.cog.add_to_playlist(music_data) 
            if not succeess:
                print("[OPTIONS_LIST/ADD] Add to playlist falied!")
                embed = discord.Embed(title="Error al agregar la cancion",color=discord.Color.red())
                embed.set_footer(text="❌ Hubo un problema")
                await interaction.response.edit_message(content=None,embed=embed,view=None)
            else:
                print("[OPTIONS_LIST/ADD] Cancion agregada correctamente")
                music_thumb = f"https://img.youtube.com/vi/{music_data.get('id')}/hqdefault.jpg"
                embed = discord.Embed(title=music_data.get("title","Unknown"),color=discord.Color.green())
                embed.set_thumbnail(url=music_thumb) 
                embed.add_field(name=f"Autor: {music_data.get('uploader')}",value="")
                embed.add_field(name="Reproducciones",value=music_data.get('view_count'))
                embed.set_footer(text="✅ Agregada correctamente")
                await interaction.response.edit_message(content=None,embed=embed,view=None)
        else:
            print("[OPTIONS_LIST/REMOVE] LOGICA DE ELIMINAR CANCION VA A IR ACA")
            music_data:MusicData = self.raw_list[index]
            vc = interaction.guild.voice_client
            print(f"VoiceClient status: {vc}")
            success = await self.cog.remove_from_playlist(song_id=music_data["internal_id"],vc=vc)
            if not success:
                music_thumb = f"https://img.youtube.com/vi/{music_data.get('id')}/hqdefault.jpg"

                error_msg = f"La canción {music_data.get("title")} no se pudo eliminar"
                embed = discord.Embed(title="❌ Error al eliminar esa cancion",description=error_msg,color=discord.Color.red())
                embed.set_thumbnail(url=music_thumb)

            else:
                music_thumb = f"https://img.youtube.com/vi/{music_data.get('id')}/hqdefault.jpg"
                success_msg = f"La canción {music_data.get("title")} fue eliminada correctamente"
                embed = discord.Embed(title="✅ Cancion eliminada correctamente",description=success_msg, color=discord.Color.green())
                embed.set_thumbnail(url=music_thumb)
            await interaction.response.edit_message(content=None, embed=embed,view=None)

class OptionsMusicView(View):
    def __init__(self,cog:Music,options_list,add:bool):
      super().__init__(timeout=45)
      self.add_item(OptionsList(cog=cog,options_list=options_list,add=add))
async def setup(bot: commands.Bot):
    print("Music cog setup")
    await bot.add_cog(Music(bot))        


"""
AREA DE BOTONES Y REPRODUCTOR UI
"""

# ⏭️ NEXT
class NextButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="⏭️", style=discord.ButtonStyle.primary)

    async def callback(self, interaction: Interaction):
        vc = interaction.guild.voice_client
        await self.cog.play_next(vc)
        await interaction.response.defer()


# ⏮️ PREV
class PrevButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="⏮️", style=discord.ButtonStyle.primary)

    async def callback(self, interaction: Interaction):
        vc = interaction.guild.voice_client
        await self.cog.play_prev(vc)
        await interaction.response.defer()


# ⏯️ PAUSE / RESUME
class PauseResumeButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="⏯️", style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: Interaction):
        vc = interaction.guild.voice_client
        result = self.cog.pause_resume_song(vc)
        await interaction.response.defer()
        await interaction.message.edit(
            embed=self.cog.build_player_embed(),
            view=PlayerView(self.cog)
        )


# 🔁 LOOP
class LoopButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(
            label="🔁",
            style=discord.ButtonStyle.success if cog.loop else discord.ButtonStyle.gray
        )

    async def callback(self, interaction: Interaction):
        self.cog.loop = not self.cog.loop
        await interaction.message.edit(
            embed=self.cog.build_player_embed(),
            view=PlayerView(self.cog)
        )


# 🔀 SHUFFLE
class ShuffleButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(
            label="🔀",
            style=discord.ButtonStyle.success if cog.shuffle else discord.ButtonStyle.gray
        )

    async def callback(self, interaction: Interaction):
        self.cog.shuffle = not self.cog.shuffle
        self.cog.rebuild_queue(self.cog.shuffle)

        await interaction.message.edit(
            embed=self.cog.build_player_embed(),
            view=PlayerView(self.cog)
        )

class PlayerView(discord.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.add_item(PrevButton(cog))
        self.add_item(PauseResumeButton(cog))
        self.add_item(NextButton(cog))
        self.add_item(LoopButton(cog))
        self.add_item(ShuffleButton(cog))

#class Button(discord.ui.Button):
#    def __init__(self,cog:Music,label:str,style:discord.ButtonStyle=discord.ButtonStyle.gray,row=None):
#        self.cog = cog
#        
#        super().__init__(label=label,style=style,row=row)
#
#    async def callback(self,interaction:Interaction):
#        print("[Button UI] Callback")

        
# Contenedor principal de la UI de este cog. Dentro de el va el select creado previamente. Este le pasa a los componentes UI los objetos necesarios, como el cog para acceder a los 
# metodos principales y en este caso, search_list, para que pueda renderizar los resultados obtenidos en el cog
#class MusicView(View):
#    def __init__(self, search_list, cog):
#        super().__init__(timeout=60)
#        self.add_item(MusicSelect(search_list, cog))
#        self.add_item(Button(style=discord.ButtonStyle.danger,label="Hola mundo",cog=cog))



