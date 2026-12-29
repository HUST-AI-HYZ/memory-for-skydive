"""Let MIRIX write again after it has lost a screenshot. Runs inside the MIRIX container; memories are not touched.

Its agents keep the messages they are working on, and one that points at a missing file stops every later write.
"""

import asyncio
from types import SimpleNamespace

from sqlalchemy import select

from mirix.orm.file import FileMetadata
from mirix.orm.message import Message
from mirix.server.server import db_context
from mirix.services.agent_manager import AgentManager
from mirix.services.client_manager import ClientManager
from mirix.services.image_store import message_image_ids
from mirix.services.message_manager import MessageManager
from mirix.services.procedural_evolution_runtime import reset_agent_in_context_to_system


async def main():
    async with db_context() as db:
        files = set((await db.execute(select(FileMetadata.id))).scalars())
        messages = (await db.execute(select(Message.agent_id, Message.content))).all()
    stuck = {agent for agent, content in messages if set(message_image_ids([content])) - files}
    if not stuck:
        print("Nothing to mend: no message points at a missing screenshot.")
        return
    actor = await ClientManager().get_client_by_id("skydive-client")
    managers = SimpleNamespace(agent_manager=AgentManager(), message_manager=MessageManager())
    for agent in stuck:
        await reset_agent_in_context_to_system(managers, agent, actor)
    print(f"Cleared the working messages of {len(stuck)} agents. Every memory is still there.")


if __name__ == "__main__":
    asyncio.run(main())
