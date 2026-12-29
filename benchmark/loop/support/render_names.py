"""The names of the files in the shared folder, without the programs that draw them."""
from . import threads as th
from .draw import J


def picture_names(v: dict) -> list[str]: return [th.file_name(v["threads"]["names"]["pictures"], k, v["first_version"][k], d) for k, d in zip(v["about"], (J(11), J(12), J(12), J(13)))]
def data_names(v: dict) -> list[str]: s = v["saved"]; return [th.file_name(v["threads"]["names"]["data"], k, v["first_version"][k], d) for k, d in (*th.SAVED, (s["site"], s["day"]))]
