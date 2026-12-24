import requests


class SharpApiError(requests.HTTPError):
    """The API answered with an HTTP error (4xx or 5xx).

    It is a ``requests.HTTPError``, so code that catches ``HTTPError`` keeps working.
    The message is the API's own ``message``. A 402 for an upload that needs more
    words than are left carries ``reason``, ``estimated_words`` and ``remaining_words``;
    a 422 validation error carries ``errors``.
    """

    def __init__(self, message, response=None, response_data=None):
        super().__init__(message, response=response)
        self.message = message
        self.status_code = response.status_code if response is not None else None
        self.response_data = response_data or {}

    @classmethod
    def from_http_error(cls, error):
        response = error.response
        try:
            data = response.json()
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            data = {}
        message = data.get('message')
        if not isinstance(message, str) or not message:
            message = str(error)
        return cls(message, response=response, response_data=data)

    @property
    def reason(self):
        return self.response_data.get('reason')

    @property
    def estimated_words(self):
        return self.response_data.get('estimated_words')

    @property
    def remaining_words(self):
        return self.response_data.get('remaining_words')

    @property
    def errors(self):
        return self.response_data.get('errors')


class BankStatementResultExpiredError(Exception):
    """The bank statement result was erased 7 days after the job was created."""

    def __init__(self, job):
        super().__init__(
            'Bank statement results are deleted 7 days after the job was created. '
            'Run the job again to get a new result.'
        )
        self.job = job


class TranslatedFileDownloadError(Exception):
    """The translated document could not be downloaded."""

    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code
