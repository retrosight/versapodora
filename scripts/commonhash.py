import hashlib
import json

def hashDictValues(d):
    values = [d[k] for k in sorted(d)]
    key = json.dumps(values, sort_keys=True, default=str).encode()
    return hashlib.md5(key).hexdigest()


def hashDictKeys(d):
    key = ",".join(sorted(d.keys())).encode()
    return hashlib.md5(key).hexdigest()
