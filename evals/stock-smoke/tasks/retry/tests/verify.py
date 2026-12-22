import configparser
import json
from pathlib import Path


def check(data):
    settings = configparser.ConfigParser(interpolation=None)
    try:
        settings.read_string(data.decode('utf-8'))
        client = dict(settings['client'])
    except (KeyError, configparser.Error, UnicodeDecodeError):
        return {'delay': 0, 'other_settings': 0}
    return {'delay': int(client.pop('retry_seconds', None) == '30'),
            'other_settings': int(settings.sections() == ['client'] and not settings.defaults()
                                  and client == {'attempts': '3'})}


if __name__ == '__main__':
    path = Path('/workspace/settings.ini')
    size = path.stat().st_size if not path.is_symlink() and path.is_file() else None
    data = path.read_bytes() if size is not None and size <= 4096 else b''
    logs = Path('/logs/verifier')
    assessment = {'bytes': size, 'settings': data.decode(errors='replace')}
    (logs / 'assessment.json').write_text(json.dumps(assessment))
    (logs / 'reward.json').write_text(json.dumps(check(data)))
