import time
from kivy.app import App
from kivy.lang import Builder
from kivy.clock import Clock
from bleak import BleakClient, BleakScanner
import xlsxwriter as xl
from uuid import uuid4
import os, sys
from safe_runner import runner
import json
from typing import Any
from tabbed_panel import PlotWidget
from math import floor, sin, cos

import logging
logging.getLogger('matplotlib').setLevel(logging.WARNING)
logging.getLogger('kivy').setLevel(logging.ERROR)

def resolve_path(path):
    if getattr(sys, "frozen", False): return os.path.abspath(os.path.join(sys._MEIPASS, path))
    else: return path

class MyApp(App):
    def __init__(self) -> None:
        self.device_name = ''
        self.device_address = ''
        self.service_uuid = ''
        self.char_uuid = ''
        self.output_dir = 'output'
        self.config_filename = 'config.json'
        self.storage_dir = 'storage'
        self.methodscript = ''
        self.devices_info = {}
        self.timeout = 10
        self.chunksize = 20
        self.reselect_device = True
        self.title = 'A2Py'
        self.solution = 0
        
        # self.configurable NECESSARILY has to go after the last storable property initialized
        self.configurable = self.__dict__
        self.service = None
        self.char = None
        self.has_loaded = False
        # followed by the initialization of the inheriting class
        super().__init__()
    
    def build(self) -> (Any | None):
        self.text_input_event = None
        self.toggle_input_event = None
        return Builder.load_file(resolve_path('myapp.kv'))
    
    def on_start(self) -> None:
        self.load()
        self.has_loaded = True
        self.plot = PlotWidget()
        self.root.ids.plot_container.add_widget(self.plot)
        return super().on_start()
    
    def _vars(self) -> dict[str, Any]:
        props = {}
        for prop in self.configurable.keys():
            # skips every property after configurable (and itself) was initialized in the constructor
            if prop == 'configurable': break
            props[prop] = vars(self)[prop]
        return props
    
    def save(self) -> None:
        try:
            assert self.has_loaded, 'Still loading, cannot save config at this time.'
            path = self.new_path(self.storage_dir, self.config_filename)
            with open(path, 'w+') as f:
                json.dump(self._vars(), f, indent=4)
            print ('Saved config.')
        except Exception as e:
            print (e)
            print ('Could not save config.')
    
    def load(self) -> None:
        try:
            path = self.new_path(self.storage_dir, self.config_filename)
            with open(path, 'r') as f:
                self.__dict__.update(json.load(f))
                if self.reselect_device:
                    self.populate_dropdown()
                    self.on_device_select(self.device_name)
                self.root.ids.script_area.text = self.methodscript
                self.root.ids.chunk_size.text = str(self.chunksize)
                self.toggle('auto_select_device', self.reselect_device)
            print ('Loaded config.')
        except Exception as e:
            print (e)
            print ('Could not load config.')

    def new_path(self, dir, filename) -> str:
        os.makedirs(dir, exist_ok=True)
        return os.path.join(dir, filename)
    
    def change_textinput(self, target, text) -> None:
        if self.text_input_event:
            Clock.unschedule(self.text_input_event)
        self.text_input_event = Clock.schedule_once(lambda dt: self._change_textinput(target, text), 1)

    # Events
    def _change_textinput(self, target, text) -> None:
        if target == 'methodscript':
            self.methodscript = text
        elif target == 'chunksize':
            self.chunksize = text
        self.save()
    
    def toggle(self, target, state) -> None:
        if self.toggle_input_event:
            Clock.unschedule(self.text_input_event)
        self.toggle_input_event = Clock.schedule_once(lambda dt: self._toggle(target, state), 1)
    
    def _toggle(self, target, state) -> None:
        if target == 'auto_select_device':
            toggle_button = self.root.ids.toggle_autoselect
            toggle_button.value = state
            toggle_button.text = f'Auto Select Device ({"On" if state else "Off"})'
            toggle_button.state = 'down' if state else 'normal'
            self.reselect_device = state
        self.save()
    
    # Runners
    @runner
    async def scan(self) -> None:
        print("Scanning for BLE devices...")
        devices_found = await BleakScanner.discover()
        devices = []
        for device in devices_found:
            if device.name == 'ArduinoBLE':
                devices.append(device)
                print(f"Device: {device.name}, Address: {device.address}")
        device_names = [device.name or "Unnamed Device" for device in devices]
        device_addresses = [device.address or 'XX:XX:XX:XX:XX:XX' for device in devices]
        self.devices_info = dict(zip(device_names, device_addresses))
        self.populate_dropdown()
        self.save()
    
    def populate_dropdown(self) -> None:
        device_dropdown = self.root.ids.device_dropdown
        def update_dropdown():
            device_dropdown.values = self.devices_info.keys()
        Clock.schedule_once(lambda dt: update_dropdown())
    
    @runner
    async def find_services(self) -> None:
        if self.device_address == '':
            print ('No Device Selected!')
            return
        async with BleakClient(self.device_address.lower(), timeout=self.timeout) as client:
            services = await client.get_services()
            for service in services:
                print(f"Service: {service.uuid} -> {service.description}")
                for char in service.characteristics:
                    if char.description == 'arduino_uuids':
                        self.service = service
                        self.char = char
                        self.service_uuid = service.uuid
                        self.char_uuid = char.uuid
                        self.save()
                    print(f"- char_uuid: {char.uuid}, Properties: {char.properties}, Description: {char.description}")
                if self.service != None and self.char != None:
                    print ('Selected the service and characteristic correctly')
    
    def on_device_select(self, name) -> None:
        for device_name, device_address in self.devices_info.items():
            if device_name == name:
                self.device_name = device_name
                self.device_address = device_address
                self.find_services()
    
    @runner
    async def connect_and_run(self, event: str) -> None:
        if self.device_name == None:
            print ('No Device Selected!')
            return
        if self.service_uuid == '':
            print ('No Service Selected! Scan for services first.')
            return
        print('Trying to connect')
        async with BleakClient(self.device_address, timeout=self.timeout) as client:
            connected = client.is_connected
            print(f'Connected: {connected}')
            if connected:
                if event == 'RCN':
                    await self.run_cycles_now(client)
                elif event == 'FNM':
                    await self.feed_new_methodscript(client)
                elif event == 'ACS':
                    await self.alter_chunk_size(client)
                elif event == 'SSN':
                    await self.select_solution_now(client)
    
    # Commands
    async def feed_new_methodscript(self, client: BleakClient) -> None:
        await client.write_gatt_char(self.char_uuid, b"FNM")
        self.methodscript = self.root.ids.script_area.text.strip()
        response = await client.read_gatt_char(self.char_uuid)
        response_str = response.decode('utf-8')
        if response_str == 'ready':
            await client.write_gatt_char(self.char_uuid, self.methodscript.encode('utf-8'))
        response = await client.read_gatt_char(self.char_uuid)
        response_str = response.decode('utf-8')
        if response_str == 'ready':
            print ('MethodScript has been successfully updated.')
            self.save()
    
    async def alter_chunk_size(self, client: BleakClient) -> None:
        await client.write_gatt_char(self.char_uuid, b"ACS")
        self.chunksize = self.root.ids.chunk_size.text
        self.validate_chunksize(self.chunksize)
        response = await client.read_gatt_char(self.char_uuid)
        response_str = response.decode('utf-8')
        if response_str == 'ready':
            await client.write_gatt_char(self.char_uuid, self.chunksize.encode('utf-8'))
        response = await client.read_gatt_char(self.char_uuid)
        response_str = response.decode('utf-8')
        if response_str == 'ready':
            print ('Chunk size has been successfully updated.')
            self.save()
    
    async def select_solution_now(self, client: BleakClient) -> None:
        await client.write_gatt_char(self.char_uuid, b"SSN")
        self.solution = self.root.ids.soluion_dropdown.text
        response = await client.read_gatt_char(self.char_uuid)
        response_str = response.decode('utf-8')
        if response_str == 'ready':
            await client.write_gatt_char(self.char_uuid, self.solution.encode('utf-8'))
        response = await client.read_gatt_char(self.char_uuid)
        response_str = response.decode('utf-8')
        if response_str == 'ready':
            print ('Solution has been successfully selected.')
            self.save()
    
    def validate_chunksize(self, text) -> None:
        if text == '':
            text = '2'
        text = int(text)
        if not(2 <= text <= 80):
            self.chunksize = self.root.ids.chunk_size.text = str(min(max(2, text), 80))
    
    @runner
    async def fake_cycles(self) -> None:
        cycles = 3
        datacollections = 5
        datacollectionsizes = 12
        chunkspercycle = datacollections * datacollectionsizes
        totalchunks = cycles * chunkspercycle
        print('Running fake cycles...')
        cycle = 1
        totalData = {1: []}
        self.plot.clear()
        async def reader(x=0):
            nonlocal totalData, cycle
            print (f'Waiting for chunk: {x}')
            if x == totalchunks:
                response_str = 'end'
            else:
                start = '|cycle|' if x % chunkspercycle == 0 else ''
                response_str = start
                X = (x % chunkspercycle)/datacollectionsizes
                y = [sin, cos, lambda x: cos(x)*sin(x), ][floor(x/chunkspercycle)](X)
                response_str += f'[{X},{y}],'
            time.sleep(.2)
            try:
                if 'end' in response_str:
                    raise Exception
                if 'cycle' in response_str and x > 0:
                    data1, _, data2 = response_str.split('|')
                    data1 = eval(f'[{data1}]')
                    totalData[cycle] += data1
                    data1 = [[d[0] for d in data1], [d[1] for d in data1]]
                    self.plot.update(cycle=cycle, data=data1)
                    cycle += 1
                    data2 = eval(f'[{data2}]')
                    totalData[cycle] = data2
                    data2 = [[d[0] for d in data2], [d[1] for d in data2]]
                    self.plot.update(cycle=cycle, data=data2)
                else:
                    *_, data = response_str.split('|')
                    data = eval(f'[{data}]')
                    totalData[cycle] += data
                    data = [[d[0] for d in data], [d[1] for d in data]]
                    self.plot.update(cycle=cycle, data=data)
                return await reader(x=x+1)
            except Exception as e:
                print (e)
                return ''
        await reader()
        print ('Finished retreiving data.')
        try:
            print('Processing data...')
            print ()
            if (len(totalData[1]) == 0):
                raise Exception('Arduino returned empty data!')
            print('Finished processing data.')
            try:
                print("Generating Excel file...")
                print('Finished generating Excel file. Check /output directory.')
            except Exception as e:
                print('Failed to generate file!')
                print(e, totalData)
        except ValueError as e:
            print('Failed reading data!')
            print(e)
    
    async def run_cycles_now(self, client: BleakClient) -> None:
        await client.write_gatt_char(self.char_uuid, b"RCN")
        print('Running cycles...')
        cycle = 1
        totalData = {1: []}
        self.plot.clear()
        async def reader(x=0):
            nonlocal totalData, cycle
            print (f'Waiting for chunk: {x}')
            response = await client.read_gatt_char(self.char_uuid)
            response_str = response.decode('utf-8')
            try:
                if 'cycle' in response_str and x > 0:
                    data1, _, data2 = response_str.split('|')
                    data1 = eval(f'[{data1}]')
                    totalData[cycle] += data1
                    data1 = [[d[0] for d in data1], [d[1] for d in data1]]
                    self.plot.update(cycle=cycle, data=data1)
                    cycle += 1
                    data2 = eval(f'[{data2}]')
                    totalData[cycle] = data2
                    data2 = [[d[0] for d in data2], [d[1] for d in data2]]
                    self.plot.update(cycle=cycle, data=data2)
                else:
                    *_, data = response_str.split('|')
                    data = eval(f'[{data}]')
                    totalData[cycle] += data
                    data = [[d[0] for d in data], [d[1] for d in data]]
                    self.plot.update(cycle=cycle, data=data)
                return await reader(x=x+1)
            except Exception as e:
                print (e)
                return ''
        await reader()
        print ('Finished retreiving data.')
        try:
            print('Processing data...')
            print ()
            if (len(totalData[1]) == 0):
                raise Exception('Arduino returned empty data!')
            print('Finished processing data.')
            try:
                print("Generating Excel file...")
                self.generate_excel(totalData)
                print('Finished generating Excel file. Check /output directory.')
            except Exception as e:
                print('Failed to generate file!')
                print(e, totalData)
        except ValueError as e:
            print('Failed reading data!')
            print(e)
        self.requestCycles = False

    def generate_excel(self, data) -> None:
        wb = xl.Workbook(self.new_path(self.output_dir, f'scatter_plot_{uuid4()}.xlsx'))
        ws_name = 'Microfluidics'
        ws = wb.add_worksheet(name=ws_name)
        chart = wb.add_chart({'type':'scatter', 'subtype':'smooth'})
        lol = lambda s: ''.join([f'${k}' for k in s])
        for k, v in data.items():
            letter = lambda s: chr(s + 65)
            x_start = f'{letter(2*k - 2)}1'
            y_start = f'{letter(2*k - 1)}1'
            x_lbl = f'X{k}'
            y_lbl = f'Y{k}'
            ws.write_column(x_start, [x_lbl] + [v[i][0] for i in range(len(v))])
            ws.write_column(y_start, [y_lbl] + [v[i][1] for i in range(len(v))])
            size = len(v)
            chart.add_series({
                'categories': f'={ws_name}!{lol(x_start[0]+"2")}:{f'${x_start[0]}${str(size)}'}',
                'values': f'={ws_name}!{lol(y_start[0]+"2")}:{f'${y_start[0]}${str(size)}'}',
                'name': f'{k} : V vs I',
                'marker': {'type': 'none'},
            })
        
        ws.insert_chart(f'{letter(5 + 2 * len(data.keys()))}6', chart)
        wb.close()
    

if __name__ == "__main__":
    MyApp().run()
