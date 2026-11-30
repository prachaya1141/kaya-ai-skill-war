class AppError(Exception):
    def __init__(self, status: int, message_th: str):
        super().__init__(message_th)
        self.status = status
        self.message = message_th
