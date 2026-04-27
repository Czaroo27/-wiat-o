"""MQTT topic contract shared between the FastAPI webapp and the controller."""

REGISTER_REQUEST = "switches/register/request"
REGISTER_ACK = "switches/register/ack"

CMD_TOPIC_PATTERN = "switches/+/cmd"
STATE_TOPIC_PATTERN = "switches/+/state"


def cmd_topic(uuid: str) -> str:
    return f"switches/{uuid}/cmd"


def state_topic(uuid: str) -> str:
    return f"switches/{uuid}/state"
