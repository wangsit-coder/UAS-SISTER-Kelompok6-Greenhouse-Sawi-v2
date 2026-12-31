import threading
import paho.mqtt.client as mqtt
from config import HOST, CA, USERS

def client(user, on_message=None, subs=(), password=None):
    ready = threading.Event()
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="pc-" + user, protocol=mqtt.MQTTv5)
    c.username_pw_set(user, password or USERS[user])
    c.tls_set(ca_certs=CA)
    c.result = None
    def on_connect(cl, u, flags, rc, props):
        cl.result = str(rc)
        for s in subs:
            cl.subscribe(s, qos=1)
        ready.set()
    c.on_connect = on_connect
    if on_message:
        c.on_message = on_message
    c.connect(HOST, 8883)
    c.loop_start()
    ready.wait(10)
    return c