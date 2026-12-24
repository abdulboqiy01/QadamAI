class ServiceError(Exception):
    """Ошибка бизнес-логики с машинным кодом и HTTP-статусом."""

    def __init__(self, code: str, status: int = 400):
        super().__init__(code)
        self.code = code
        self.status = status


def not_found() -> ServiceError:
    return ServiceError("not_found", 404)
