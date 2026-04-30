
import asyncio
from code import interact
import random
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

## Event Listeners
    @commands.Cog.listener()
    async def on_ready(self):
        print("Music cog is up!")
        print(f"Music cog commmands: {len(self.__cog_app_commands__)}")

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
                await vc.disconnect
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
        search_list = [{"internal_id":uuid.uuid4(),"title":video['title'][:99],"url":f"https://www.youtube.com/watch?v={video['id']}","uploader":video["uploader"],"view_count":video['view_count'] } for video in search_entries]
        search_list.sort(key=lambda x:x['view_count'] or 0,reverse=True)
        
        # Creamos la clase MusicView, la cual genera la interfaz UI con el select para elegir las canciones
        view = MusicView(search_list,self)

        await interaction.followup.send(
            "Selecciona una canción:",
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
                pos = random.randint(self.current_index +1,len(self.queue))
                self.queue.insert(pos,music_data)
            else:
                self.queue.append(music_data)
            print(f"[ADD_TO_PLAYLIST] updated queue: {self.queue}")
            return True


    """

    FUNCIONES AUXILIARES DEL BOT DE MUSICA

    """
        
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
    
    @app_commands.command(name="loop_queue",description="Activa el loop de la cola de reproduccion usando com parametro 'true', 'si' o '1'.")
    async def alternate_loop(self,interaction:Interaction, set_loop_state:str):
        print("[ALTERNATE_LOOP] Init")
        activate_opts = ['true','si','1']
        if activate_opts.__contains__(set_loop_state.lower()):
            self.loop = True
            print(f"[ALTERNATE_LOOP] loop status: {self.loop}")
            await interaction.response.send_message("Se activo el bucle!")
        else:
            self.loop = False
            print(f"[ALTERNATE_LOOP] loop status: {self.loop}")
            await interaction.response.send_message("Se desactivo el bucle!")
    
    @app_commands.command(name="shuffle_queue",description="Activa esta funcion para activar el modo aleatorio usando com parametro 'true', 'si' o '1'. ")
    async def alternate_shuffle(self,interaction:Interaction,set_shuffle_state:str):
        print("[ALTERNATE_SHUFFLE] Init")
        activate_opts = ['true','si','1']
        if activate_opts.__contains__(set_shuffle_state.lower()):
            self.shuffle = True
            print(f"[ALTERNATE_SHUFFLE] shuffle status: {self.loop}")
            self.shuffle_queue(True)
            await interaction.response.send_message("Se activo el modo aleatorio!")
            
        else:
            self.shuffle = False
            print(f"[ALTERNATE_SHUFFLE] shuffle status: {self.loop}")
            self.shuffle_queue(False)
            await interaction.response.send_message("Se desactivo el modo aleatorio!")
            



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
        
        print(f"[PLAY_NEXT] index={self.current_index}, queue_length={len(self.queue)}")

    async def play_prev(self,vc:discord.VoiceClient):
        print(f"[PLAY_PREV] Init")
         
        self.current_index = max(self.current_index -2, -1)
        print(f"[PLAY_PREV] index={self.current_index}, queue_length={len(self.queue)}")

        if vc.is_playing() or vc.is_paused():
            vc.stop()
        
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

    def shuffle_queue(self,do_shuffle:bool):
        if not self.queue:
            print(f"[SHUFFLE_QUEUE] Queue is falsy")
            return
        if self.queue and do_shuffle:
            self.queue = random.sample(self.main_queue,len(self.main_queue))
            self.current_index = 0
        if self.queue and not do_shuffle:
            self.queue = self.main_queue.copy()
            self.current_index = 0
            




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


# Contenedor principal de la UI de este cog. Dentro de el va el select creado previamente
class MusicView(View):
    def __init__(self, search_list, cog):
        super().__init__(timeout=60)
        self.add_item(MusicSelect(search_list, cog))


async def setup(bot: commands.Bot):
    print("Music cog setup")
    await bot.add_cog(Music(bot))

