"""Provision a client in the MIRIX image and write its key to a private mount."""

import asyncio
import os
from pathlib import Path

from mirix.orm.errors import NoResultFound
from mirix.schemas.client import Client
from mirix.schemas.organization import Organization
from mirix.security.api_keys import generate_api_key
from mirix.services.client_manager import ClientManager
from mirix.services.organization_manager import OrganizationManager


async def main():
    os.umask(0o077)
    destination = Path("/credentials/api-key")
    if destination.exists():
        raise SystemExit("Key file already exists")
    organization = await OrganizationManager().create_organization(
        Organization(id="skydive-org", name="MIRIX for Skydive")
    )
    manager = ClientManager()
    client_id = "skydive-client"
    try:
        await manager.get_client_by_id(client_id)
    except NoResultFound:
        await manager.create_client(Client(
            id=client_id, name="Desktop", organization_id=organization.id,
            write_scope="read_write", read_scopes=["read_write"],
        ))
    key = generate_api_key()
    await manager.create_client_api_key(client_id, key, name="Desktop")
    with destination.open("x", encoding="ascii") as output:
        output.write(key + "\n")


if __name__ == "__main__":
    asyncio.run(main())
