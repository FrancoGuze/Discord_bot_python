
import asyncio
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

        self.playlist = [] # Aqui guardamos la lista de las canciones inmutables
        self.queue = [] # Y aqui la cola de reproduccion
        self.current_index = 0

        self.skip_active = True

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
    async def remove_bot(self,vc: discord.VoiceClient | None=None): 
        if not vc:
            print("[REMOVE_BOT] VoiceClient Prop came as null")
            return
        else:
            print("[REMOVE_BOT] VoiceClient found, bos is begin disconnected")
            await vc.disconnect()

#
    """
    
    --------------------------------------------------          Music Player managment functions        --------------------------------------------------
    
    """
## Usamos la url del audio para generar el track de audio para discord
    def get_audio_url(self,audio_url:str):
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

    async def play_next(self, vc: discord.VoiceClient):
        print('[PLAY_NEXT] Function init')
    
        if not self.queue:
            print('[PLAY_NEXT] Queue is empty')
            return
        
        # Definimos la cancion a reproducir
        if self.current_index >=len(self.queue):
            return
        next_song: MusicData = self.queue[self.current_index]

        print(f'[PLAY_NEXT] Reproduciendo {next_song["title"]}')

        # En caso de tener precargada una url, la utilizamos y limpiamos el cache
        if (
            self.next_song_in_queue
            and self.next_song_in_queue["internal_id"] == next_song["internal_id"]
            and self.next_song_in_queue.get("audio_url")
        ):
            # Usamos el valor guardado en cache
            audio_url = self.next_song_in_queue["audio_url"]
    
            # limpiar cache
            self.next_song_in_queue = None
        
        else:
            #En caso de no tener cache, simplemente ejecutamos la busqueda de la url. Usamos asyncio para delegar la ejecuccion a otro hilo y no frenar el flujo de la funcion
            audio_url = await asyncio.to_thread(self.get_audio_url, next_song["url"])
    

        #Si no conseguimos la url del audio, simplemente pasamos a la siguiente cancion en la lista ejecutando de nuevo play_next y cortando este proceso actual  
        if not audio_url:
            print("[PLAY_NEXT] No audio_url, skip")
            await self.play_next(vc)
            return
        

        #Si todo salio bien y conseguimos el audio_url, creamos el track de audio para discord
        source = self.get_audio_track(audio_url)
    
        # Como antes, si falla a creacion del track de audio, re-ejecutamos play_next y cortamos el proceso actual 
        if not source:
            print("[PLAY_NEXT] Source inválido, saltando canción")
            await self.play_next(vc)
            return
    
        # Si todo sale bien hasta ahora, entonces se evalua si se puede tener un preload de la siguiente cancion
        
        if self.queue and self.current_index + 1 < len(self.queue):
            print("[PLAY_NEXT] Comienzo If del preload")
            next_up = self.queue[self.current_index +1]
            next_id = next_up["internal_id"]
            print(f"[PLAY_NEXT] Next_up: {next_up}")

            async def preload():
                print("[PLAY_NEXT/PRELOAD] function init")
                try:
                    url = await asyncio.to_thread(self.get_audio_url, next_up["url"])
    
                    # validar que sigue siendo el siguiente (evita race conditions)
                    if self.queue and self.current_index+1 < len(self.queue) and self.queue[self.current_index+1]["internal_id"] == next_id :
                        self.next_song_in_queue = {
                            "internal_id": next_id,
                            "audio_url": url
                        }
    
                except Exception as e:
                    print(f"[PLAY_NEXT/PRELOAD ERROR] {e}")
    
            asyncio.create_task(preload())
    
        # Funcion que se ejecuta cuando termina la cancion actual /  Recursividad controlada
        def play_after(error):
            if error:
                print(f"[PLAY_AFTER/ERROR] Error log: {error}")


            #Manejar el cambio del indice si la flag lo permite

            if self.skip_active:
                self.current_index += 1
            else:
                self.skip_active = True

            



            future = asyncio.run_coroutine_threadsafe(
                self.play_next(vc),
                self.bot.loop
            )
    
            try:
                future.result()
            except Exception as e:
                print(f"[PLAY_AFTER/ERROR] Error log: {e}")
    
        
        
        #Reproducir el audio track que se preparo arriba
        vc.play(
                source,
                after=play_after
            )
        
    """
    
    --------------------------------------------------          Main Music Control functions        --------------------------------------------------
    
    """
    @app_commands.command(name="start_music_bot", description="Comienza a reproducir musica! La playlist debe tener canciones para funcionar")
    async def start_music(self,interaction:Interaction):
        if len(self.queue) == 0:
            print("[CMD/START_MUSIC] queue is empty")
            await interaction.response.send_message("La lista de reproduccion esta vacia")
            return

        user_connected = self.is_user_in_vc(interaction)
        bot_connected = self.is_bot_in_vc(interaction)
        print(user_connected, bot_connected)
        if not user_connected["user_in_vc"]:
            await interaction.response.send_message("Debes estar en un canal de voz")
            return
        
        vc = interaction.guild.voice_client
        vc = await self.add_move_bot(vc=vc,channel=user_connected["channel"])
        await interaction.response.send_message(f"El bot se conecto al canal {user_connected['channel']}!", ephemeral=True)
        await self.play_next(vc)

    @app_commands.command(name="pause_resume_music",description="Pausa y reanuda la musica actual!")
    async def pause_resume_music(self,interaction:Interaction):
        print("[PAUSE_RESUME_MUSIC] Function init")

        vc: discord.VoiceClient | None= interaction.guild.voice_client
        if not vc:
            print("[PAUSE_RESUME_MUSIC] VoiceClient isnt active")
            await interaction.response.send_message("Parece que el bot no se encuentra activo o no hay musica en este momento",ephemeral=True)
            return

        if vc.is_playing() and not vc.is_paused():
            vc.pause()
            await interaction.response.send_message("Pausado!",ephemeral=True)
            return

        if not vc.is_playing() and vc.is_paused():
            vc.resume()
            await interaction.response.send_message("Reanudado!",ephemeral=True)
            return
            
    @app_commands.command(name="skip_music", description="Saltar la cancion actual!")
    async def skip_music(self,interaction:Interaction):
        print("[SKIP_MUSIC] Function init")

        vc:discord.VoiceClient | None = interaction.guild.voice_client
        if self.current_index +1 > len(self.queue):
            print("[SKIP_MUSIC] this is the last song")
            await interaction.response.send_message("Parece que el bot no se encuentra activo o no hay musica en este momento",ephemeral=True)  
            return
        if not vc or not vc.is_playing():
            print("[SKIP_MUSIC] VoiceClient isnt active")
            await interaction.response.send_message("Parece que el bot no se encuentra activo o no hay musica en este momento",ephemeral=True)
            return

        if vc.is_playing() or vc.is_paused():
            vc.stop()

        await interaction.response.send_message("⏭️ Canción saltada",ephemeral=True)
        await asyncio.sleep(0.1)

    @app_commands.command(name="prev_music", description="Vuelve a cancion anterior!")
    async def prev_music(self,interaction:Interaction):
        vc:discord.VoiceClient | None = interaction.guild.voice_client

        

        if not vc or not vc.is_playing():
            print("[PREV_MUSIC] VoiceClient isnt active")
            await interaction.response.send_message("Parece que el bot no se encuentra activo o no hay musica en este momento",ephemeral=True)
            return
        if self.current_index <= 0:
            print("[PREV_MUSIC] VoiceClient isnt active")
            await interaction.response.send_message("Parece que no hay mas canciones antes",ephemeral=True)
            return
        if self.current_index > 0 and (vc.is_playing() or vc.is_paused()):
            self.current_index -= 1
            self.skip_active = False
            vc.stop()
            await interaction.response.send_message("⏮️ Cancion anterior",ephemeral=True)


        
   


    @app_commands.command(name="remove_music_bot", description="Quita al bot del chat de voz")
    async def remove_bot_from_vc(self,interaction:Interaction):
        vc = interaction.guild.voice_client
        await self.remove_bot(vc=vc)
        self.queue = []
        self.current_index =0
        self.next_song_in_queue = None
        await interaction.response.send_message("Se quito el bot del canal de voz")
## Playlist managment functions
    @app_commands.command(name="playlist",description="Ver la playlist actual")
    async def see_playlist(self, interaction:Interaction):
        if not self.playlist or len(self.playlist) == 0:
            await interaction.response.send_message(f"La playlist esta vacia. Usa el comando add_to_playlist para agregar canciones!")
        else:
            await interaction.response.send_message("\n".join(f"{i}. {video['uploader']} - {video['title']}" for i, video in enumerate(self.playlist,start=1)))

    
    @app_commands.command(name="add_to_playlist",description="Ingresa un nombre y selecciona la opcion que prefieras")
    async def search_and_add(self,interaction:Interaction,music:str):
        await interaction.response.defer()
        def search_yt(search:str):
            with yt_dlp.YoutubeDL(self.yt_multi_opts) as ylp:
                return ylp.extract_info(f"ytsearch6:{search}",download=False)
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
            return
        else:
            self.playlist.append(music_data)
            self.queue.append(music_data)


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


    # Esta funcion se ejecuta cuando el usuario elige una opcion. AL elegir la opcion, devuelve una respuesta
    async def callback(self, interaction: Interaction):
        index = int(self.values[0])
        selected = self.search_list[index]
        print(selected)
        await self.cog.add_to_playlist(selected)
        await interaction.response.send_message(
            f"**{selected['title']}** fue agregada a la playlist"
        )


# Contenedor principal de la UI de este cog. Dentro de el va el select creado previamente
class MusicView(View):
    def __init__(self, search_list, cog):
        super().__init__(timeout=60)
        self.add_item(MusicSelect(search_list, cog))


async def setup(bot: commands.Bot):
    print("Music cog setup")
    await bot.add_cog(Music(bot))


      # async def fruit_autocomplete(self, interaction: Interaction, current: str):
    #     return [
    #         app_commands.Choice(name=f, value=f)
    #         for f in self.fruits
    #         if current.lower() in f.lower()
    #     ]

    # # Esta función se ejecuta mientras el usuario escribe     
    # @app_commands.command(name="test")
    # @app_commands.autocomplete(fruit=fruit_autocomplete)
    # async def autocomplete_test(self, interaction: Interaction, fruit: str):
    #     await interaction.response.send_message(fruit)
    
    #  Music player managment functions
        
    # @app_commands.command(name="music_test", description="Music cog test function")
    # async def music_test_fn(self,interaction:Interaction):
    #     print(f"[MUSIC_TEST_FN] Function start")
    #     #Revisamos primero si el usuario no se encuentra en un chat de voz 
    #     if not interaction.user.voice:
    #         print("DEFINITIVAMENTE el user no esta en el chat de voz")
    #         await interaction.response.send_message("No puedes ejecutar esta funcion si no estas en un chat de voz...",ephemeral=True)
    #         return
    #     # Guardamos en variables el canal de voz del usuario, y el estado acual del voice client
    #     channel = interaction.user.voice.channel
    #     vc = interaction.guild.voice_client
    #     print(f"[MUSIC_TEST_FN] Channel {channel}")
    #     print(f"[MUSIC_TEST_FN] Voice Client {vc}")
    #     # En caso de que el voice client exista, lo movemos al canal donde esta el usuario, y en caso contrario, lo creamos usando el channel.connect() (Esto lo crea por debajo automaticamente)
    #     if vc:
    #         await vc.move_to(channel)
    #     else:
    #         await channel.connect()
            
    #     await interaction.response.send_message(f"Bot conectado a {channel.name}") #\n{ interaction.user.voice.channel}

    # @app_commands.command(name="start_music", description="Comienza a escuchar musica! Este comando agrega al bot si la playlist tiene canciones")
    # async def start_music(self,interaction:Interaction):

    #     vc:discord.VoiceClient | None = interaction.guild.voice_client

    #     # def play_track(vc,audio_url):
    #     #     print(f"[PLAY_TRACK] URL: {audio_url[:80]}...")  # primeros 80 chars

    #     #     if vc.is_playing():
    #     #         vc.stop()

    #     #     source = discord.FFmpegPCMAudio(
    #     #         audio_url,
    #     #         before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -headers 'User-Agent: Mozilla/5.0'",
    #     #         options="-vn"
    #     #     )
    #     #     vc.play(discord.PCMVolumeTransformer(source, volume=0.5))
    #     user_in_vc = self.is_user_in_vc(interaction=interaction,vc=vc)
    #     print(f'The bot is active? {user_in_vc}')
    #     if not vc:
    #         print("No hay voice client")
    #         if not interaction.user.voice:
    #             print(f"{interaction.user.name} no se encuentra en un chat de voz")
    #             await interaction.response.send_message("Es necesario que estes dentro de un **canal de voz** para ejecutar este comando")
    #             return
    #         elif interaction.user.voice:
    #             channel= interaction.user.voice.channel

    #             await channel.connect()
    #             await interaction.response.send_message(f"Se agrego el bot al canal {channel.name}")
    #             vc:discord.VoiceClient | None = interaction.guild.voice_client
    #     if not self.playlist:
    #         await interaction.response.send_message("La playlist está vacía")
    #         return
    #     else:
    #         print("entro en el else")
    #         # play_track(self.playlist[0]['stream_url'])
    
