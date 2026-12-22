import configparser
import json
from pathlib import Path


def check(text):
    settings = configparser.ConfigParser(interpolation=None)
    try:
        settings.read_string(text)
        client = dict(settings['client'])
    except (KeyError, configparser.Error):
        return {'delay': 0, 'other_settings': 0}
    return {'delay': int(client.pop('retry_seconds', None) == '30'),
            'other_settings': int(settings.sections() == ['client'] and not settings.defaults()
                                  and client == {'attempts': '3'})}


if __name__ == '__main__':
    text = Path('/workspace/settings.ini').read_text()
    logs = Path('/logs/verifier')
    (logs / 'assessment.json').write_text(json.dumps({'settings': text}))
    (logs / 'reward.json').write_text(json.dumps(check(text)))
