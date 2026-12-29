"""Atomic replacement of generated tabular reports."""
import os
import tempfile

def atomic_csv(frame,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,suffix='.tmp')
    try:
        with os.fdopen(fd,'w',newline='') as f: frame.to_csv(f,index=False)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
