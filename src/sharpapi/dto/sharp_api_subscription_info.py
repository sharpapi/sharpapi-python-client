from datetime import datetime


def _parse_datetime(value):
    """Parse the API's ISO 8601 timestamps; None stays None (e.g. trial_ends when not on a trial)."""
    if value is None:
        return None
    # Python 3.10's fromisoformat() does not accept a trailing "Z".
    if isinstance(value, str) and value.endswith('Z'):
        value = value[:-1] + '+00:00'
    return datetime.fromisoformat(value)


class SharpApiSubscriptionInfo:
    def __init__(self, data):
        self.timestamp = _parse_datetime(data['timestamp'])
        self.on_trial = data['on_trial']
        self.trial_ends = _parse_datetime(data.get('trial_ends'))
        self.subscribed = data['subscribed']
        self.current_subscription_start = _parse_datetime(data.get('current_subscription_start'))
        self.current_subscription_end = _parse_datetime(data.get('current_subscription_end'))
        self.current_subscription_reset = _parse_datetime(data.get('current_subscription_reset'))
        self.subscription_words_quota = data['subscription_words_quota']
        self.subscription_words_used = data['subscription_words_used']
        self.subscription_words_used_percentage = data['subscription_words_used_percentage']
        self.requests_per_minute = data.get('requests_per_minute')
