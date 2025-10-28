import threading
import asyncio
from functools import wraps

def runner(fn):
    @wraps(fn)
    def threader(*args, **kwargs):
        def target():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(fn(*args, **kwargs))
        
        threading.Thread(target=target).start()
    return threader