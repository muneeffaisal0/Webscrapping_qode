# utils.py
import logging, time, random
from functools import wraps

def setup_basic_logging(level=logging.INFO):
    logging.basicConfig(format='[%(asctime)s] %(levelname)s %(name)s: %(message)s', level=level)

def retry(exceptions, tries=3, delay=1, backoff=2):
    def deco(func):
        @wraps(func)
        def f(*a, **kw):
            mtries, mdelay = tries, delay
            while mtries > 1:
                try:
                    return func(*a, **kw)
                except exceptions as e:
                    logging.getLogger(func.__name__).warning(f"Exception {e}, retrying in {mdelay}s")
                    time.sleep(mdelay)
                    mtries -= 1
                    mdelay *= backoff
            return func(*a, **kw)
        return f
    return deco
