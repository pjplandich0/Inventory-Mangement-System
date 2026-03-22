import datetime
import random
import string

def now():
    """Get current timestamp as formatted string"""
    return datetime.datetime.now().isoformat(sep=' ', timespec='seconds')

def gen_supplier_id():
    """Generate unique supplier ID (e.g. SUP-20251123-7G4J)"""
    ts = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"SUP-{ts}-{suffix}"

def gen_receipt_number():
    """Generate unique receipt number"""
    ts = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"RCP-{ts}-{suffix}"

