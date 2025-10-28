import asyncio
from bleak import BleakScanner, BleakClient


class myapp:
    def __init__(self) -> None:
        self.device = None
    
    async def scan_for_ble_devices(self):
        print("Scanning for BLE devices...")
        devices = await BleakScanner.discover()
        for device in devices:
            if device.name == 'ArduinoBLE':
                self.device = device
                print(f"Device: {device.name}, Address: {device.address}")
    
    async def discover_services(self):
        async with BleakClient(self.device.address) as client:
            services = await client.get_services()
            for service in services:
                print(f"Service: {service.uuid} -> {service.description}")
                for char in service.characteristics:
                    print(f"- char_uuid: {char.uuid}, Properties: {char.properties}, Description: {char.description}")


if __name__ == '__main__':
    # Run the scanner
    app = myapp()
    asyncio.run(app.scan_for_ble_devices())
    asyncio.run(app.discover_services())
