# backend/mqtt_listener.py
import paho.mqtt.client as mqtt, os, json, time
class MQTTListener:
    def __init__(self, broker=None, port=1883, topic=None, on_sensor=None):
        self.broker = broker or os.getenv('MQTT_BROKER', 'localhost')
        self.port = int(os.getenv('MQTT_PORT', port))
        self.topic = topic or os.getenv('MQTT_TOPIC', 'kumbh/sensors')
        self.on_sensor = on_sensor
        self.client = mqtt.Client()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, rc):
        print('MQTT connected', rc)
        client.subscribe(self.topic)

    def _on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
        except Exception:
            data = {'raw': msg.payload.decode()}
        if self.on_sensor:
            self.on_sensor(data)

    def start(self):
        try:
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_forever()
        except Exception as e:
            print('MQTT start failed', e)
            # retry loop
            while True:
                try:
                    time.sleep(5)
                    self.client.connect(self.broker, self.port, 60)
                    self.client.loop_forever()
                except Exception as e:
                    print('retry mqtt', e)
