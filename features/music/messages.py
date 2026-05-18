# Playback messages
MSG_PLAYLIST_EMPTY = "La playlist esta vacia. Usa el comando add_to_playlist para agregar canciones!"
MSG_NO_RESULTS = "No se encontraron resultados. Intenta con otra búsqueda."
MSG_SELECT_ADD = "Selecciona una canción:"
MSG_SELECT_REMOVE = "Selecciona las canciones que querés eliminar"
MSG_REMOVE_RESULT = "Se eliminaron {count} canción correctamente"
MSG_REMOVE_RESULT_DETAILS = "Se eliminaron {count} canciones:\n{songs}"
MSG_REMOVE_RESULT_SINGLE = "Se eliminó 1 canción:\n{songs}"
MSG_REMOVE_FAILED = "No se pudo eliminar la canción"
MSG_REMOVE_PARTIAL = "Se eliminaron {removed} de {total} canciones"

MSG_BOT_REMOVED = "Se quito el bot del canal de voz"
MSG_START_REQUIRES_VC = "Tienes que estar dentro de un canal de voz para poder iniciar el bot"
MSG_BOT_STARTED = "Bot de música iniciado"

MSG_SKIPPED = "Se avanzó en la lista"
MSG_PREV = "Se retrocedió en la lista"
MSG_NO_ACTIVE_PLAYBACK = "No hay reproducción activa en este momento"
MSG_TRANSPORT_UNAVAILABLE = "No hay un canal de voz activo"

MSG_LOOP_ON = "Se activo el modo bucle!"
MSG_LOOP_OFF = "Se desactivo el modo bucle!"
MSG_SHUFFLE_ON = "Se activo el modo aleatorio!"
MSG_SHUFFLE_OFF = "Se desactivo el modo aleatorio!"

MSG_PAUSE_RESULT_PAUSED = "Canción pausada"
MSG_PAUSE_RESULT_RESUMED = "Canción reanudada"
MSG_PAUSE_RESULT_IDLE = "No hay reproducción activa"
MSG_PAUSE_RESULT_UNAVAILABLE = "No hay un canal de voz activo"

MSG_UNEXPECTED_ERROR = "Ocurrió un error inesperado. Intentá nuevamente."

# Playlist messages
MSG_PLAYLIST_SAVED = "Playlist guardada exitosamente"
MSG_PLAYLIST_DELETED = "Playlist eliminada"
MSG_PLAYLIST_NOT_FOUND = "Playlist no encontrada"
MSG_PLAYLIST_EXISTS = "Ya existe una playlist con ese nombre"
MSG_PLAYLIST_LIST_EMPTY = "No hay playlists guardadas"
MSG_PLAYLIST_LOADED_REPLACE = "Playlist reemplazada"
MSG_PLAYLIST_LOADED_APPEND = "Canciones agregadas a la queue"
MSG_PLAYLIST_MAIN_QUEUE_EMPTY = "La queue está vacía. Agregá canciones antes de guardar."
MSG_DB_INIT_SUCCESS = "Base de datos inicializada correctamente"

# Vibe messages
MSG_VIBE_SET = "Vibe configurado: {vibe}"
MSG_VIBE_CLEARED = "Vibe eliminado"
MSG_VIBE_CURRENT = "Tu vibe actual: {vibe}"
MSG_VIBE_NOT_SET = "No tenés un vibe configurado. Usá /set_vibe para establecer uno."
MSG_VIBE_TOO_LONG = "El vibe es muy largo. Máximo 100 caracteres."

# Volume messages
MSG_VOLUME_UP = "Volumen: {volume}%"
MSG_VOLUME_DOWN = "Volumen: {volume}%"
MSG_VOLUME_SET = "Volumen establecido: {volume}%"
MSG_VOLUME_MIN = "Volumen mínimo: 0%"
MSG_VOLUME_MAX = "Volumen máximo: 100%"
MSG_VOLUME_NO_PLAYBACK = "No hay reproducción activa"

# Favourite messages
MSG_FAVOURITE_ADDED = "⭐ Canción agregada a favoritos"
MSG_FAVOURITE_REMOVED = "Canción removida de favoritos"
MSG_FAVOURITE_ALREADY_EXISTS = "Esta canción ya está en favoritos"
MSG_FAVOURITE_NOT_FOUND = "Canción no encontrada en favoritos"
MSG_FAVOURITE_NO_SONG = "No hay canción reproduciéndose"
MSG_FAVOURITE_EMPTY = "No hay canciones en favoritos"
MSG_FAVOURITE_LOADED = "Cargadas {count} canciones de favoritos"
MSG_FAVOURITE_LOAD_REPLACE = "Favoritos cargados (reemplazando queue actual)"
MSG_FAVOURITE_LOAD_APPEND = "Favoritos agregados a la queue"
MSG_FAVOURITE_REMOVE_SELECT = "Selecciona la canción que quieres eliminar de favoritos"

# Disconnect messages
MSG_BOT_DISCONNECTED = "Bot desconectado del canal de voz"

# Rejected messages
MSG_REJECTED_EMPTY = "No hay canciones rechazadas."
MSG_REJECTED_LIST_TITLE = "Canciones Rechazadas"
MSG_REJECTED_UNBAN_SUCCESS = "'{artist} - {title}' fue removida de la lista de rechazadas."
MSG_REJECTED_UNBAN_FAIL = "No se pudo remover la canción de la lista de rechazadas."
MSG_REJECTED_ADDED_TITLE = "Canción Rechazada"
MSG_REJECTED_ADDED_DESC = "'{artist} - {title}' fue agregada a la lista de rechazadas."