from ..enums.sharp_api_job_status_enum import SharpApiJobStatusEnum
from ..enums.sharp_api_job_type_enum import SharpApiJobTypeEnum
import json


class SharpApiJob:
    def __init__(self, id, type, status, result):
        self.id = id
        self.type = type
        self.status = status
        self.result = result

    def get_id(self):
        return self.id

    def get_type(self):
        return self.type

    def get_status(self):
        return self.status

    def get_result_json(self):
        """The result as an indented JSON string, or None."""
        result = self.get_result_dict()
        if result is None:
            return None
        if isinstance(result, str):
            return result
        return json.dumps(result, indent=2)

    def get_result_dict(self):
        """The result decoded from JSON, or None.

        The status endpoint returns the result as a JSON string; this decodes it.
        """
        if self.result is None:
            return None
        if isinstance(self.result, (str, bytes)):
            try:
                return json.loads(self.result)
            except ValueError:
                return self.result
        return self.result

    def get_result_object(self):
        """The result exactly as the API returned it (usually a JSON string)."""
        return self.result

