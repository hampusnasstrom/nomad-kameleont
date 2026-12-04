class KameleontException(Exception):
    """
    Super class for all Kameleont exceptions
    """
    pass


class KameleontImportError(KameleontException):
    """
    Raised if import fails
    """

    def __init__(self, message: str, user_message: str = "Unknown import error, see log for details."):
        """
        Init method for KameleontImportError exception

        :param message: Detailed message for log
        :type message: str
        :param user_message: Message to display to user
        :type user_message: str
        """
        self.message = message
        self.user_message = user_message
        super(KameleontImportError, self).__init__(self.message)

    def get_user_message(self) -> str:
        return self.user_message


class KameleontStoragePathError(KameleontException):
    """
    Raised if the storage path is not valid
    """

    def __init__(self, message: str):
        """
        Init method for KameleontStoragePathError exception

        :param message: Detailed message for log
        :type message: str
        """
        self.message = message
        super(KameleontStoragePathError, self).__init__(self.message)


class KameleontUserError(KameleontException):
    """
    Raised if the user is not valid
    """

    def __init__(self, message: str):
        """
        Init method for KameleontUserError exception

        :param message: Detailed message for log
        :type message: str
        """
        self.message = message
        super(KameleontUserError, self).__init__(self.message)
