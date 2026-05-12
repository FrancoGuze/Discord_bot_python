from ...messages import MSG_DB_INIT_SUCCESS


class DbInitUseCase:
    def execute(self, cog) -> str:
        cog.repo.tables_creation()
        return MSG_DB_INIT_SUCCESS