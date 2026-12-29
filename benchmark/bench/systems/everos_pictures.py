"""EverOS with its own eyes: one message per screenshot with a text item and an image item; the model of its [multimodal] section is the writer. systems/IMAGES.md."""
from __future__ import annotations

from datetime import datetime

from ._pictures import Pictures, data, heading
from .everos import USER, EverOS


class EverOSPictures(Pictures, EverOS):
    title = "EverOS, own eyes"
    of = "everos"

    def clock_env(self) -> dict[str, str]:
        """start() of the text version puts this into the environment of the server; the section for pictures comes with it."""
        s = self.settings(); return {**super().clock_env(), "EVEROS_MULTIMODAL__MODEL": s["SYS_LLM_MODEL"], "EVEROS_MULTIMODAL__BASE_URL": s["SYS_LLM_URL"], "EVEROS_MULTIMODAL__API_KEY": s["SYS_LLM_KEY"]}

    async def take_in(self, group, batch):
        self.day = "desktop-" + batch["occurred_at"][:10]
        messages = [{"sender_id": USER, **({"sender_name": self.person} if self.person else {}), "role": "user", "timestamp": int(datetime.fromisoformat(s["t"].replace("Z", "+00:00")).timestamp() * 1000),
                     "content": [{"type": "text", "text": heading(s)}, {"type": "image", "base64": data(s["path"]), "ext": "jpg"}]} for s in group]
        await self.memory("add", session_id=self.day, messages=messages); return await self.settle()
