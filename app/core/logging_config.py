import logging, sys, json


class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {'level': record.levelname, 'logger': record.name, 'message': record.getMessage()}
        if record.exc_info:
            payload['exc'] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging():
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = []
    root.setLevel(logging.INFO)
    root.addHandler(handler)
