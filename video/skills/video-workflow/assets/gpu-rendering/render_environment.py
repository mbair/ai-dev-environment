"""Configure D-drive render scratch for this process and its descendants."""
import os
from pathlib import Path

def configure(root=r'D:\Szimi\Kozos\Rendering\runtime'):
    base=Path(root).resolve()
    if os.name=='nt' and base.drive.upper()!='D:':
        raise ValueError(f'Render runtime must be on D:, got {base}')
    paths={
        'TEMP':base/'temp', 'TMP':base/'temp', 'TMPDIR':base/'temp',
        'XDG_CACHE_HOME':base/'cache', 'npm_config_cache':base/'npm-cache',
        'NODE_COMPILE_CACHE':base/'node-cache',
    }
    for key,path in paths.items():
        path.mkdir(parents=True,exist_ok=True)
        os.environ[key]=str(path)
    return {key:str(path) for key,path in paths.items()}
