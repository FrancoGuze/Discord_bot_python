from ...messages import MSG_LOOP_OFF, MSG_LOOP_ON


class AlternateLoopUseCase:
    async def execute(self, cog, set_loop_state: bool) -> str:
        cog.state.loop = set_loop_state
        return MSG_LOOP_ON if set_loop_state else MSG_LOOP_OFF
