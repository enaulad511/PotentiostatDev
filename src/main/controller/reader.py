import asyncio
from bleak import BleakClient

address = "b0:b2:1c:56:88:12"  # Your Arduino's Bluetooth MAC address


# address = "b0:b2:1c:56:af:7a"

async def discover_services(address):
    async with BleakClient(address) as client:
        services = await client.get_services()
        for service in services:
            print(f"Service: {service.uuid} -> {service.description}")
            for char in service.characteristics:
                print(f"- char_uuid: {char.uuid}, Properties: {char.properties}, Description: {char.description}")

asyncio.run(discover_services(address))
