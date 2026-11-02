import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def find_openssl():
    """Use an existing executable only; never install a TLS test dependency."""
    import os
    import shutil
    found = shutil.which('openssl')
    if found:
        return found
    git = shutil.which('git')
    candidates = []
    if git:
        candidates.extend([Path(git).parent.parent / 'usr/bin/openssl.exe',
                           Path(git).parent.parent / 'mingw64/bin/openssl.exe'])
    candidates.append(Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Git/usr/bin/openssl.exe')
    return next((str(p) for p in candidates if p.is_file()), None)
