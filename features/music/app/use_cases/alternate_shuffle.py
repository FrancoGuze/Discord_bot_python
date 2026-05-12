from ...messages import MSG_SHUFFLE_OFF, MSG_SHUFFLE_ON


class AlternateShuffleUseCase:
    async def execute(self, cog, set_shuffle_state: bool) -> str:
        cog.state.shuffle = set_shuffle_state
        cog.player.rebuild_queue(do_shuffle=set_shuffle_state)
        return MSG_SHUFFLE_ON if set_shuffle_state else MSG_SHUFFLE_OFF