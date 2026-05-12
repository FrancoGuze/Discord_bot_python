from ...messages import MSG_BOT_REMOVED


class DisconnectUseCase:
    async def execute(self, cog, interaction) -> str:
        vc = interaction.guild.voice_client
        await cog.remove_bot(vc=vc, interaction=interaction)

        cog.state.queue = []
        cog.state.main_queue = []
        cog.state.current_index = 0
        cog.state.current_song = None
        cog.state.is_skipping = False
        cog.state.next_song_in_queue = None

        return MSG_BOT_REMOVED