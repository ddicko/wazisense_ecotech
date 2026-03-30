import subprocess
import json
import sys
import os
import argparse
import pprint
import traceback
import re
import csv
import time
import math

chirpstack_api_token = 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJjaGlycHN0YWNrIiwiaXNzIjoiY2hpcnBzdGFjayIsInN1YiI6IjE4NDhmYTk2LWUzZjYtNDllZS04N2I5LWFhMjUwNThhMzZiZiIsInR5cCI6ImtleSJ9.XSMIq3OIF2Bznmy8TQefpeWJW_VU3f7Yy53-co1iI2o'
chirpstack_tenant_id = '4e0f9d40-409b-4181-8ed4-f1f0fece0637'

# default_user = 'info@ecotechmali.com'
# default_password = 'Thingsboard-ETM-2025!'

default_user = 'tenant@thingsboard.org'
default_password = 'hjE4s;Z563'
thingsboard_server_url = 'http://83.228.213.160:8081'

output_dir = 'sensor_management_data'

verbose = True
def log(msg):
    if verbose: print(msg)

class ThingsBoardAPI:

    def __init__(self):
        self.server_url = thingsboard_server_url
        self.token = None
        self.user = default_user
        self.password = default_password

    def connect(self, user=None, password=None):
        self.token = None
        if user is not None: self.user = user
        if password is not None: self.password = password
        if os.path.exists("thingsboard_token.json"):
            with open("thingsboard_token.json", "r") as f:
                self.token = json.load(f)
            if self.test_connexion(): 
                return
            else: self.token = None
        if self.token is None: self.authentification()            
        if self.test_connexion():
            log('- connected to thingsboard')
        else:
            log('- [Fatal error] thingsboard authentication failed')
            sys.exit(1)

    def authentification(self):
        log('- authenticating to Thingsboard')
        auth_command = f"curl -X POST \
            --header 'Content-Type: application/json' \
            --header 'Accept: application/json' \
            -d '{{\"username\":\"{self.user}\",\"password\":\"{self.password}\"}}' \
            '{self.server_url}/api/auth/login'"
        result = subprocess.run(auth_command, shell=True, capture_output=True, text=True)
        data = json.loads(result.stdout)
        print('\n\n',data)
        self.token = data['token']
        with open("thingsboard_token.json", "w") as f:
            json.dump(self.token, f, indent=4)
        log('- authentification ok')

    def test_connexion(self):
        result = subprocess.run(
            f'curl "{self.server_url}/api/auth/user" \
                -H "X-Authorization: Bearer {self.token}" \
                -H "Accept: application/json"',
            shell=True, capture_output=True, text=True
        )
        user = json.loads(result.stdout)
        if 'id' in user: return True
        if 'message' in user and 'token' in user['message'].lower() and 'expired' in user['message'].lower():
            log('- token expired')
            return False
        else: return True

    def get_asset_list(self, filter=None):
        result = subprocess.run(
            f'curl -X GET \
                "{self.server_url}/api/tenant/assets?pageSize=1000&page=0" \
                -H "X-Authorization: Bearer {self.token}" \
                -H "Accept: application/json"',
            shell=True, capture_output=True, text=True
        )
        assets = json.loads(result.stdout)
        if filter is not None:
            print(f'- Filtering assets with filter "{filter}"')
            filters = [f.strip() for f in filter.split(',') if f.strip()]
            asset_list = assets['data'] if isinstance(assets, dict) and 'data' in assets else assets
            filtered_assets = [asset for asset in asset_list if all(f in asset['name'] for f in filters)]
            if isinstance(assets, dict) and 'data' in assets:
                assets['data'] = filtered_assets
            else:
                assets = filtered_assets
        return assets

    def get_asset_by_name(self, name):
        assets = self.get_asset_list()
        asset_list = assets['data'] if isinstance(assets, dict) and 'data' in assets else assets
        for asset in asset_list:
            if asset['name'] == name:
                return asset
        return None

    def get_entity_names_by_filter(self, entity_type, filter):
        entity_type = entity_type.upper()

        if entity_type == "DEVICE":
            entities = self.get_device_list(filter)
            entity_list = entities['data']
        elif entity_type == "ASSET":
            entities = self.get_asset_list(filter)
            entity_list = entities['data'] if isinstance(entities, dict) and 'data' in entities else entities
        else:
            log(f'- [Fatal error] Unsupported entity type "{entity_type}" for filtering')
            return None

        return [entity['name'] for entity in entity_list]

    def get_device_list(self, filter=None):
        result = subprocess.run(
            f'curl -X GET "{self.server_url}/api/tenant/devices?page=0&pageSize=1000" \
                -H "X-Authorization: Bearer {self.token}"',
            shell=True, capture_output=True, text=True
        )
        devices = json.loads(result.stdout)
        if filter is not None:
            print(f'- Filtering devices with filter "{filter}"')
            filters = [f.strip() for f in filter.split(',')]
            devices['data'] = [dev for dev in devices['data'] if all(f in dev['name'] for f in filters)]
        return devices
    
    def get_device_by_name(self, name):
        devices = self.get_device_list()
        for dev in devices['data']:
            if dev['name'] == name:
                return dev
        return None

    def get_device_relations(self, device_name=None, device_id=None, direction="FROM"):
        if device_id is None:
            if device_name is None:
                log('- [Fatal error] Please provide either device_name or device_id')
                return None
            device = self.get_device_by_name(device_name)
            if device is None:
                log(f'- Device "{device_name}" not found')
                return None
            device_id = device['id']['id']

        direction = direction.upper()
        if direction not in ['FROM', 'TO']:
            log(f'- [Fatal error] Invalid relation direction "{direction}". Use FROM or TO.')
            return None

        if direction == 'FROM':
            query = f"fromId={device_id}&fromType=DEVICE"
        else:
            query = f"toId={device_id}&toType=DEVICE"

        result = subprocess.run(
            f'curl -s -X GET "{self.server_url}/api/relations/info?{query}" \
                -H "X-Authorization: Bearer {self.token}" \
                -H "Accept: application/json"',
            shell=True, capture_output=True, text=True
        )

        try:
            relations = json.loads(result.stdout)
        except:
            log('- [Fatal error] Failed to decode relations response')
            return None

        return relations    

    def add_relation(self,
                     from_name,
                     to_name,
                     relation_type,
                     from_type="DEVICE",
                     to_type="DEVICE",
                     type_group="COMMON"):
        from_type = from_type.upper()
        to_type = to_type.upper()

        supported_types = ["DEVICE", "ASSET"]
        if from_type not in supported_types or to_type not in supported_types:
            log('- [Fatal error] Supported relation entity types are DEVICE and ASSET')
            return None

        if from_type != "ASSET":
            from_entity = self.get_device_by_name(from_name)
        else:
            from_entity = self.get_asset_by_name(from_name)
        if from_entity is None:
            log(f'- {from_type.title()} "{from_name}" not found')
            return None

        if to_type != "ASSET":
            to_entity = self.get_device_by_name(to_name)
        else:
            to_entity = self.get_asset_by_name(to_name)
        if to_entity is None:
            log(f'- {to_type.title()} "{to_name}" not found')
            return None

        relation_data = {
            "from": {
                "entityType": from_type,
                "id": from_entity['id']['id']
            },
            "to": {
                "entityType": to_type,
                "id": to_entity['id']['id']
            },
            "type": relation_type,
            "typeGroup": type_group
        }

        data_str = json.dumps(relation_data)
        result = subprocess.run(
            f'curl -s -X POST "{self.server_url}/api/relation" \
                -H "X-Authorization: Bearer {self.token}" \
                -H "Accept: application/json" \
                -H "Content-Type: application/json" \
                -d \'{data_str}\'',
            shell=True, capture_output=True, text=True
        )

        response = result.stdout.strip()
        if response:
            try:
                return json.loads(response)
            except:
                return response

        log(f'- Relation "{relation_type}" created: {from_name} -> {to_name}')
        return relation_data

    def add_relations(self,
                      from_name,
                      to_name,
                      relation_type,
                      from_type="DEVICE",
                      to_type="DEVICE",
                      type_group="COMMON"):
        if not isinstance(from_name, list) or not all(isinstance(item, str) for item in from_name):
            log('- [Fatal error] add_relations expects from_name to be a list of strings')
            return None

        if not isinstance(to_name, list) or not all(isinstance(item, str) for item in to_name):
            log('- [Fatal error] add_relations expects to_name to be a list of strings')
            return None

        from_names = [item.strip() for item in from_name if item.strip()]
        to_names = [item.strip() for item in to_name if item.strip()]

        if len(from_names) == 0 or len(to_names) == 0:
            log('- [Fatal error] add_relations requires at least one source and one target name')
            return None

        created_relations = []
        failed_relations = []

        for current_from_name in from_names:
            for current_to_name in to_names:
                relation = self.add_relation(from_name=current_from_name,
                                             to_name=current_to_name,
                                             relation_type=relation_type,
                                             from_type=from_type,
                                             to_type=to_type,
                                             type_group=type_group)
                if relation is None:
                    failed_relations.append({
                        "from_name": current_from_name,
                        "to_name": current_to_name,
                        "relation_type": relation_type
                    })
                else:
                    created_relations.append(relation)

        return {
            "created": created_relations,
            "failed": failed_relations
        }

    def get_device_profile_list(self):
        result = subprocess.run(
            f'curl -X GET "{self.server_url}/api/deviceProfiles?page=0&pageSize=100" \
                -H "X-Authorization: Bearer {self.token}"',
            shell=True, capture_output=True, text=True
        )
        device_profiles = json.loads(result.stdout)
        return device_profiles

    def get_customer_list(self):
        try:
            result = subprocess.run(
                f'curl -s -X GET "{self.server_url}/api/customers?page=0&pageSize=100" \
                    -H "X-Authorization: Bearer {self.token}"',
                shell=True, capture_output=True, text=True
            )
            customers = json.loads(result.stdout)
        except: 
            return None
        return customers

    def delete_device(self, device_name):
        device = self.get_device_by_name(device_name)
        if device is None:
            log(f'- Device "{device_name}" not found')
            return None
        device_id = device['id']['id']
        result = subprocess.run(
            f'curl -X DELETE "{self.server_url}/api/device/{device_id}" \
                -H "X-Authorization: Bearer {self.token}"',
            shell=True, capture_output=True, text=True
        )
        return result.stdout

    def create_device(self, name, type="Default", device_profile_name=None, customer=None, label=None):
        device_data = {
            "name": name,
            "type": type
        }
        
        if device_profile_name is not None:
            device_profile_id = self.get_device_profile_id_by_name(device_profile_name)
            if device_profile_id is not None:
                device_data["deviceProfileId"] = {"entityType": "DEVICE_PROFILE", "id": device_profile_id}

        if customer is not None and not customer == "info@ecotechmali.com":
            customer_id = self.get_customer_id_by_name(customer)
            if customer_id is not None:
                device_data["customerId"] = { "entityType": "CUSTOMER", "id": customer_id }

        if label is not None:
            device_data["label"] = label

        data_str = json.dumps(device_data)
        
        try:
            result = subprocess.run(
                f'curl -X POST "{self.server_url}/api/device" \
                    -H "X-Authorization: Bearer {self.token}" \
                    -H "Content-Type: application/json" \
                    -d \'{data_str}\'',
                shell=True, capture_output=True, text=True
            )
            device = json.loads(result.stdout)
            device_id=device['id']['id']
        except:
            log(f'- [Fatal error] Failed to create device: {json.loads(result.stdout)["message"]}')
            sys.exit(1)
        
        try:
            result = subprocess.run(
                f'curl -s -X GET "{self.server_url}/api/device/{device_id}/credentials" \
                    -H "X-Authorization: Bearer {self.token}"',
                shell=True, capture_output=True, text=True
            )
        except:
            log(f'- [Fatal error] Failed to get device credentials: {json.loads(result.stdout)["message"]}')
            sys.exit(1)
        credentials = json.loads(result.stdout)
        credential_id = credentials["credentialsId"]
        device['accessToken'] = credential_id
        return device

    def get_device_profile_id_by_name(self, name):
        device_profiles = self.get_device_profile_list()
        for profile in device_profiles['data']:
            if profile['name'] == name:
                return profile['id']['id']
        log(f'- Device profile "{name}" not found. Use --thingsboard --get-device-profile-list to see available profiles. ')
        return None

    def get_customer_id_by_name(self, name):
        customers = self.get_customer_list()
        if customers is None: return None
        for customer in customers['data']:
            print(customer)
            if customer['title'] == name:
                return customer['id']['id']
        log(f'- Customer "{name}" not found')
        return None
    
    def send_fake_telemetry(self, device_token, telemetry):
        data_str = json.dumps(telemetry)
        try:
            result = subprocess.run(
                f'curl -X POST "{self.server_url}/api/v1/{device_token}/telemetry" \
                    -H "Content-Type: application/json" \
                    -d \'{data_str}\'',
                shell=True, capture_output=True, text=True
            )
            return result.stdout
        except:
            log(f'- [Fatal error] Failed to send telemetry: {json.loads(result.stdout)["message"]}')
            sys.exit(1)

    def fake_telemetry(self):
        t = time.time()
        temp = 25.0
        water = 15.0
        conduct = 300.0
        bat = round(3.3 + 0.5 * math.sin(t/(5*300) * 2 * math.pi + 2*math.pi/3) , 2)
        telemetry = {"object": {"temp_SOIL": temp, "water_SOIL": water, "conduct_SOIL": conduct, "BAT": bat}}
        print(f'Sending telemetry: {telemetry} to UTG-APV-Humidity-1')
        self.send_fake_telemetry("25ozIkSYC54DumZOp09T", telemetry)
        return

    def fake_telemetry_2(self):
        try:
            period = 1200
            T0 = time.time()
            while True:
                t = time.time() - T0

                temp = round(20 + 10 * math.sin(t/300 * 2 * math.pi), 2)
                water = round(50 + 30 * math.sin(t/(1.5*300) * 2 * math.pi + math.pi/4), 2)
                conduct = round(300 + 100 * math.sin(t/(2*300) * 2 * math.pi + math.pi/3), 2)
                bat = round(3.3 + 0.5 * math.sin(t/(5*300) * 2 * math.pi + 2*math.pi/3) , 2)
                telemetry = {"object": {"temp_SOIL": temp, "water_SOIL": water, "conduct_SOIL": conduct, "BAT": bat}}
                print(f'Sending telemetry: {telemetry} to UTG-APV-Humidity-1')
                self.send_fake_telemetry("sGThuMkWMWxqtYirwB3Q", telemetry)


                temp = round(20 + 8 * math.sin(t/250 * 2 * math.pi), 2)
                water = round(50 + 25 * math.sin(t/(1.8*300) * 2 * math.pi + math.pi/12), 2)
                conduct = round(300 + 80 * math.sin(t/(1.5*300) * 2 * math.pi + math.pi/5), 2)
                bat = round(3.3 + 0.3 * math.sin(t/(7*300) * 2 * math.pi + 1.2*2*math.pi/3) , 2)
                telemetry = {"object": {"temp_SOIL": temp, "water_SOIL": water, "conduct_SOIL": conduct, "BAT": bat}}
                print(f'Sending telemetry: {telemetry} to UTG-APV-Humidity-2')
                self.send_fake_telemetry("vFIePsKd3lKff4E0ROsm", telemetry)


                bat = round(3.2 + 0.3 * math.sin(t/(7*300) * 2 * math.pi + 1.7*2*math.pi/3) , 2)
                distance = round(100 + 50 * math.sin(t/(4*300) * 2 * math.pi + math.pi/6), 2)
                telemetry = {"object": {"BAT": bat, "distance": distance}}
                print(f'Sending telemetry: {telemetry} to UTG-General-Ultrasonic-0')
                self.send_fake_telemetry("oVuuyQ6gkRjpOx6iz2Ku", telemetry)

                Water_deep_cm = round(200 + 80 * math.sin(t/(6*300) * 2 * math.pi + math.pi/8), 2)
                bat = round(3.2 + 0.3 * math.sin(t/(7*300) * 2 * math.pi + 0.5*2*math.pi/3) , 2)
                telemetry = {"object": {"Water_deep_cm": Water_deep_cm, "BAT": bat}}
                self.send_fake_telemetry("Gv503yFAAmczx90Wxj0n", telemetry)

                turbidity = round(5 + 3 * math.sin(t/400 * 2 * math.pi + 1.2 * 2 * math.pi), 2)
                bat = round(3.2 + 0.3 * math.sin(t/(7*300) * 2 * math.pi + 0.8*2*math.pi/3) , 2)
                telemetry = {"object": {"turbidity": turbidity, "BAT": bat}}
                print(f'Sending telemetry: {telemetry} to UTG-General-Turbidity-0')
                self.send_fake_telemetry("Z0wTrXAcGHrQWRnR2ZT6", telemetry)

                time.sleep(period)
        except KeyboardInterrupt:
            print('\n[Telemetry Stopped]')
            return


class ChirpStackAPI:
    
    def __init__(self):
        self.api_token = chirpstack_api_token
        self.tenant_id = chirpstack_tenant_id
        self.base_url = 'http://83.228.213.160:8090'

    def get_device_profile_list(self):
        result = subprocess.run(
            f'curl -s \
                -H "Grpc-Metadata-Authorization: Bearer {self.api_token}" \
                "{self.base_url}/api/device-profiles?tenantId={self.tenant_id}&limit=100"',
            shell=True, capture_output=True, text=True
        )
        device_profiles = json.loads(result.stdout)
        log(f'- Retrieved {len(device_profiles["result"])} device profiles from ChirpStack')
        return device_profiles

    def get_device_profile_id_by_name(self, name):
        result = subprocess.run(
            f'curl -s \
                -H "Grpc-Metadata-Authorization: Bearer {self.api_token}" \
                "{self.base_url}/api/device-profiles?tenantId={self.tenant_id}&limit=100"',
            shell=True, capture_output=True, text=True
        )
        device_profiles = json.loads(result.stdout)['result']
        for dp in device_profiles:
            if dp['name'] == name:
                return dp['id']
        log(f'- Device profile "{name}" not found. Use --chirpstack --device-profile-list to see available profiles. ')
        return None

        return device_profiles

    def get_application_list(self):
        result = subprocess.run(
            f'curl -s \
                -H "Grpc-Metadata-Authorization: Bearer {self.api_token}" \
                "{self.base_url}/api/applications?tenantId={self.tenant_id}&limit=100"',
            shell=True, capture_output=True, text=True
        )
        application_list = json.loads(result.stdout)
        return application_list

    def get_application_by_name(self, name):
        app_list = self.get_application_list()
        for app in app_list['result']:
            if app['name'] == name:
                return app
        return None

    def delete_application(self, app_name):
        app = self.get_application_by_name(app_name)
        if app is None:
            log(f'- Application "{app_name}" not found')
            return None
        app_id = app['id']
        result = subprocess.run(
            f'curl -X DELETE "{self.base_url}/api/applications/{app_id}" \
                -H "Grpc-Metadata-Authorization: Bearer {self.api_token}"',
            shell=True, capture_output=True, text=True
        )
        return result.stdout

    def create_application(self, app_name, description, device_token):
        
        if self.get_application_by_name(app_name) is not None:
            log(f'- [Fatal error] Application "{app_name}" already exists')
            sys.exit(1)

        curl_cmd = f"curl -X POST \
            --header 'Content-Type: application/json' \
            --header 'Accept: application/json' \
            --header 'Authorization: Bearer {self.api_token}' \
            -d '{{\"application\":{{\"name\":\"{app_name}\",\"description\":\"{description}\",\"tenant_id\":\"{self.tenant_id}\"}}}}' \
            '{self.base_url}/api/applications'"

        result = subprocess.run(
            curl_cmd,
            shell=True, capture_output=True, text=True
        )
        
        app = json.loads(result.stdout)
        
        http_url = f'{self.server_url}/api/v1/{device_token}/telemetry'

        cmd = f"""curl -X POST \
            --header 'Content-Type: application/json' \
            --header 'Grpc-Metadata-Authorization: Bearer {self.api_token}' \
            -d '{{"integration":{{"applicationId":"{app['id']}","eventEndpointUrl":"{http_url}"}}}}' \
            '{self.base_url}/api/applications/{app['id']}/integrations/http'"""

        result = subprocess.run(
            cmd,
            shell=True, capture_output=True, text=True
        )
        return app

    def create_device(self,
                      name,
                      description,
                      application_id,
                      dev_eui,
                      dev_addr,
                      network_session_key,
                      application_session_key,
                      device_profile_id):
                
        curl_cmd = f"curl -X POST {self.base_url}/api/devices \
        --header 'Content-Type: application/json' \
        --header 'Grpc-Metadata-Authorization: Bearer {self.api_token}' \
        -d '{{ \
            \"device\": {{ \
                \"name\": \"{name}\", \
                \"description\": \"{description}\", \
                \"devEui\": \"{dev_eui}\", \
                \"applicationId\": \"{application_id}\", \
                \"deviceProfileId\": \"{device_profile_id}\", \
                \"skipFcntCheck\": true \
            }} \
        }}'"

        result = subprocess.run(
            curl_cmd,
            shell=True, capture_output=True, text=True
        )

        curl_activate = f"curl -X POST \
        -H 'Content-Type: application/json' \
        -H 'Grpc-Metadata-Authorization: Bearer {self.api_token}' \
        \"{self.base_url}/api/devices/{dev_eui}/activate\" \
        -d '{{ \
            \"deviceActivation\": {{ \
            \"devEui\": \"{dev_eui}\", \
            \"devAddr\": \"{dev_addr}\", \
            \"appSKey\": \"{application_session_key}\", \
            \"nwkSEncKey\": \"{network_session_key}\", \
            \"fCntUp\": 0, \
            \"nFCntDown\": 0, \
            \"aFCntDown\": 0 \
            }} \
        }}'"

        result = subprocess.run(
            curl_activate,
            shell=True, capture_output=True, text=True
        )        

def parse_dragino_config(file_path):
    data = {}
    items = [ { 'id': "DEUI", 'cfg_id': 'AT+DEUI', 'name': 'Device EUI' },
              { 'id': "APPEUI", 'cfg_id': 'AT+APPEUI', 'name': 'Application EUI' },
              { 'id': "APPKEY", 'cfg_id': 'AT+APPKEY', 'name': 'Application Key' },
              { 'id': "DADDR", 'cfg_id': 'AT+DADDR', 'name': 'Device Address' },
              { 'id': "NWKSKEY", 'cfg_id': 'AT+NWKSKEY', 'name': 'Network Session Key' },
              { 'id': "APPSKEY", 'cfg_id': 'AT+APPSKEY', 'name': 'Application Session Key' },
              { 'id': "MODEL", 'cfg_id': 'AT+MODEL', 'name': 'Device Model' } ]

    with open(file_path, "r") as f:
        lines = f.readlines()
    for line in lines:
        line = line.strip()
        line = line.replace('"', '').strip()

        for it in items:
            if it['cfg_id'] not in line:
                continue
            value = line.split(it['cfg_id']+"=")[-1]
            m = re.search(
                 r"([\w\s]+),",
                 value
            )
            if m:
                value = m.group(1)
                value = value.replace(' ', '')
                data[it['id']] = value
            else:
                print('Fatal error while parsing dragino output file')
    return data


def create_sensor_architecture_procedure(tb_user, tb_password, json_config_path, name, profile, doc, force=False):
    thingsboard_device_name = name
    thingsboard_device_profile_name = profile
    thingsboard_device_label = doc
    chirpstack_device_name = thingsboard_device_name + "-device"
    chirpstack_device_description = "device pour le capteur " + thingsboard_device_name + " : " + doc
    chirpstack_device_profile_name = profile
    chirpstack_app_name = thingsboard_device_name + "-app"
    chirpstack_app_description = "application pour le device " + thingsboard_device_name + " : " + doc

    output_file_data = {}
    cs_api = ChirpStackAPI()
    tb_api = ThingsBoardAPI()
    tb_api.connect(user=tb_user, password=tb_password)


    output_file_data['thingsboard_device_name'] = thingsboard_device_name
    output_file_data['thingsboard_device_profile_name'] = thingsboard_device_profile_name
    output_file_data['thingsboard_device_label'] = thingsboard_device_label
    output_file_data['chirpstack_device_name'] = chirpstack_device_name
    output_file_data['chirpstack_device_description'] = chirpstack_device_description
    output_file_data['chirpstack_device_profile_name'] = chirpstack_device_profile_name
    output_file_data['chirpstack_app_name'] = chirpstack_app_name
    output_file_data['chirpstack_app_description'] = chirpstack_app_description

    # Sensor brut data
    sensor_data = parse_dragino_config(json_config_path)
    for needed_key in ['DEUI', 'DADDR', 'NWKSKEY', 'APPSKEY']:
        if needed_key not in sensor_data:
            print(f'[Fatal error] missing "{needed_key}" in sensor configuration')
            sys.exit(1)
    log('- Sensor brut data ok.')
    output_file_data['sensor_data'] = sensor_data

    # check that the application does not already exist
    if cs_api.get_application_by_name(chirpstack_app_name) is not None:
        log(f'- Application "{chirpstack_app_name}" already exists {"" if force else "(use --force to delete it)"}')
        if force:
            log('- force option enabled, deleting existing application')
            cs_api.delete_application(chirpstack_app_name)
        else:
            sys.exit(1)

    if tb_api.get_device_by_name(thingsboard_device_name) is not None:
        log(f'- ThingsBoard device "{thingsboard_device_name}" already exists {"" if force else "(use --force to delete it)"}')
        if force:
            log('- force option enabled, deleting existing device')
            tb_api.delete_device(thingsboard_device_name)
        else:
            sys.exit(1)

    # check that the device profiles exists
    chirpstack_device_profile_id = cs_api.get_device_profile_id_by_name(chirpstack_device_profile_name)
    if chirpstack_device_profile_id is None:
        log(f'- [Fatal error] ChirpStack device profile "{chirpstack_device_profile_name}" not found')
        sys.exit(1)
    if tb_api.get_device_profile_id_by_name(thingsboard_device_profile_name) is None:
        log(f'- [Fatal error] ThingsBoard device profile "{thingsboard_device_profile_name}" not found')
        sys.exit(1)

    log('- Everything seems to be ok, creating sensor architecture')    

    tb_api.connect(user=tb_user, password=tb_password)
    device = tb_api.create_device(name=thingsboard_device_name,
                                  type="Default",
                                  customer="info@ecotechmali.com",
                                  device_profile_name=thingsboard_device_profile_name,
                                  label=thingsboard_device_label)
    if tb_api.get_device_by_name(thingsboard_device_name) is None:
        log(f'- [Fatal error] Failed to create ThingsBoard device "{thingsboard_device_name}"')
        sys.exit(1)
    log(f'- ThingsBoard device created.')
    output_file_data['thingsboard_device'] = device

    application = cs_api.create_application(chirpstack_app_name, chirpstack_app_description, device['accessToken'])
    if cs_api.get_application_by_name(chirpstack_app_name) is None:
        log(f'- [Fatal error] Application "{chirpstack_app_name}" already exists')
        sys.exit(1)
    log(f'- ChirpStack application created.')
    output_file_data['chirpstack_application'] = application

    dev_eui = sensor_data['DEUI']
    dev_addr = sensor_data['DADDR']
    network_session_key = sensor_data['NWKSKEY']
    application_session_key = sensor_data['APPSKEY']

    device = cs_api.create_device(chirpstack_device_name,
                                    chirpstack_device_description,
                                    application['id'], 
                                    dev_eui,
                                    dev_addr,
                                    network_session_key,
                                    application_session_key,
                                    chirpstack_device_profile_id)
    log(f'- ChirpStack device created.')

    os.makedirs(output_dir, exist_ok=True)
    json_output_path = f'{output_dir}/{thingsboard_device_name}_sensor_architecture.json'
    with open(json_output_path, "w", encoding="utf-8") as f:
        json.dump(output_file_data, f, indent=4, ensure_ascii=False)
    os.system(f'cp {json_config_path} {output_dir}/{thingsboard_device_name}_sensor_brut_data.json')
    log(f'- Sensor architecture global data saved into {json_output_path}')

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Sensor Management Tool")
    parser.add_argument("--user", default=default_user, help="ThingsBoard username")
    parser.add_argument("--password", default=default_password, help="ThingsBoard password")
    parser.add_argument("--sensor-config", default=None, help="Path to sensor configuration file")
    parser.add_argument("--create-sensor-architecture", action="store_true", help='Create full sensor architecture. Ex: python sensor-mngt.py --create-sensor-architecture --json ../dragino/draguino_config.json --name toto --profile DRAGINO-PS-LB --doc "le device toto est là"')
    parser.add_argument("--name", default=None, help="Name for the sensor architecture")
    parser.add_argument("--profile", default=None, help="Profile for the sensor architecture")
    parser.add_argument("--doc", default=None, help="Description for the sensor architecture")
    parser.add_argument("--json", default=None, help="json file")
    parser.add_argument("--filter-device", default=None, help="filter device by name (ThingsBoard only), ex: --filter-device APV will return only the device with name containing containing APV, for instance UTG-APV-Humidity-1, etc... One can use several filter separated by comma, ex: --filter-device APV,Humidity will return all devices with name containing APV or Humidity")
    parser.add_argument("--delete-device", default=None, help="Delete device by name (ThingsBoard only)")
    parser.add_argument("--device-relations", default=None, nargs='?', const='__use_filter__', help="Get relations for a device name (ThingsBoard only). If omitted, uses --filter-device to select devices.")
    parser.add_argument("--relation-direction", default=None, choices=["FROM", "TO", "BOTH", "from", "to", "both"], help="Direction for --device-relations (FROM, TO, or BOTH). Default: BOTH")
    parser.add_argument("--add-relation", action="store_true", help="Create a ThingsBoard relation between two entities")
    parser.add_argument("--relation-from", default=None, help="Source entity name for --add-relation")
    parser.add_argument("--relation-from-filter", default=None, help="Comma-separated source name filters for --add-relation")
    parser.add_argument("--relation-from-type", default="DEVICE", choices=["DEVICE", "ASSET", "device", "asset"], help="Source entity type for --add-relation")
    parser.add_argument("--relation-to", default=None, help="Target entity name for --add-relation")
    parser.add_argument("--relation-to-filter", default=None, help="Comma-separated target name filters for --add-relation")
    parser.add_argument("--relation-to-type", default="DEVICE", choices=["DEVICE", "ASSET", "device", "asset"], help="Target entity type for --add-relation")
    parser.add_argument("--relation-type", default=None, help="Relation type for --add-relation, ex: ValveControl")
    parser.add_argument("--delete-application", default=None, help="Delete application by name (ChirpStack only)")
    parser.add_argument("--delete-architecture", default=None, help="Delete architecture by name (clean chirpstack and thingsboard elements)")
    parser.add_argument("--create-all-devices", default=None, help="create all devices from a cvs file, ex: python sensor_mngt.py --thingsboard --create-all-devices ../misc/nomenclature-ecotech.csv --force (ou --delete ou rien if one does not want to modify existing devices)")

    parser.add_argument("--test", action="store_true", help="Internal Test mode")
    parser.add_argument("--verbose", action="store_true", help="verbose mode")
    parser.add_argument("--chirpstack", action="store_true", help="ChirpStack mode")
    parser.add_argument("--thingsboard", action="store_true", help="ThingsBoard mode")
    parser.add_argument("--force", action="store_true", help="Force mode (delete existing items during architecture creation)")
    parser.add_argument("--delete", action="store_true", help="Delete mode")
    parser.add_argument("--fake-telemetry", action="store_true", help="create and post a fake telemetry")

    parser.add_argument("--device-list", action="store_true", help="Get list of devices")
    parser.add_argument("--asset-list", action="store_true", help="Get list of assets (ThingsBoard only)")
    parser.add_argument("--device-profile-list", action="store_true", help="Get list of device profiles")
    parser.add_argument("--application-list", action="store_true", help="Get list of applications (ChirpStack only)")
    args = parser.parse_args()

    user = args.user
    password = args.password
    sensor_config = args.sensor_config
    
    if (not args.test and\
        not args.chirpstack and\
        not args.thingsboard and\
        sensor_config is None and\
        not args.create_sensor_architecture and\
        args.delete_architecture is None) or (args.chirpstack and args.thingsboard):
        print('Please select either --chirpstack or --thingsboard mode')
        sys.exit(1)

    chirpstack_mode = args.chirpstack
    thingsboard_mode = args.thingsboard

    if thingsboard_mode and args.device_list:
        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)
        filter = args.filter_device
        devices = tb_api.get_device_list(filter)
        if args.verbose:
            json_str = json.dumps(devices, indent=4)
            print(json_str)
        else:
            print('Available devices:')
            for dev in devices['data']:
                print(f'  - {dev["name"]}')

    if thingsboard_mode and args.asset_list:
        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)
        assets = tb_api.get_asset_list()
        if args.verbose:
            json_str = json.dumps(assets, indent=4)
            print(json_str)
        else:
            print('Available assets:')
            asset_list = assets['data'] if isinstance(assets, dict) and 'data' in assets else assets
            for asset in asset_list:
                print(f'  - {asset["name"]}')

    if thingsboard_mode and args.delete_device:
        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)
        tb_api.delete_device(args.delete_device)

    if thingsboard_mode and args.add_relation:
        if args.relation_from is not None and args.relation_from_filter is not None:
            print('Please use either --relation-from or --relation-from-filter')
            sys.exit(1)
        if args.relation_to is not None and args.relation_to_filter is not None:
            print('Please use either --relation-to or --relation-to-filter')
            sys.exit(1)
        if args.relation_from is None and args.relation_from_filter is None:
            print('Please provide a source entity with --relation-from or --relation-from-filter')
            sys.exit(1)
        if args.relation_to is None and args.relation_to_filter is None:
            print('Please provide a target entity with --relation-to or --relation-to-filter')
            sys.exit(1)
        if args.relation_type is None:
            print('Please provide a relation type with --relation-type')
            sys.exit(1)

        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)

        if args.relation_from_filter is not None:
            from_names = tb_api.get_entity_names_by_filter(args.relation_from_type,
                                                           args.relation_from_filter)
        else:
            from_names = [args.relation_from]

        if args.relation_to_filter is not None:
            to_names = tb_api.get_entity_names_by_filter(args.relation_to_type,
                                                         args.relation_to_filter)
        else:
            to_names = [args.relation_to]

        if from_names is None or len(from_names) == 0:
            print('No source entity matches the provided filter')
            sys.exit(1)
        if to_names is None or len(to_names) == 0:
            print('No target entity matches the provided filter')
            sys.exit(1)

        relations = tb_api.add_relations(from_name=from_names,
                                         from_type=args.relation_from_type,
                                         to_name=to_names,
                                         to_type=args.relation_to_type,
                                         relation_type=args.relation_type)
        if relations is None:
            sys.exit(1)
        if args.verbose:
            print(json.dumps(relations, indent=4))
        else:
            print(f'- created {len(relations["created"])} relation(s)')
            if len(relations['failed']) > 0:
                print(f'- failed {len(relations["failed"])} relation(s)')

    if thingsboard_mode and args.device_relations is not None:
        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)

        # Resolve the list of device names to query
        if args.device_relations == '__use_filter__':
            if args.filter_device is None:
                print('Please provide a device name with --device-relations or a filter with --filter-device')
                sys.exit(1)
            device_names = [dev['name'] for dev in tb_api.get_device_list(args.filter_device)['data']]
            if not device_names:
                print(f'No device matches filter "{args.filter_device}"')
                sys.exit(1)
        else:
            device_names = [args.device_relations]

        asked_direction = args.relation_direction.upper() if args.relation_direction else 'BOTH'
        directions = ['FROM', 'TO'] if asked_direction == 'BOTH' else [asked_direction]

        all_results = {}
        for device_name in device_names:
            all_relations = {}
            for direction in directions:
                relations = tb_api.get_device_relations(device_name=device_name, direction=direction)
                if relations is None:
                    sys.exit(1)
                all_relations[direction] = relations
            all_results[device_name] = all_relations

        if args.verbose:
            print(json.dumps(all_results, indent=4))
        else:
            for device_name, all_relations in all_results.items():
                for direction, relations in all_relations.items():
                    print(f'Relations ({direction}) for {device_name}:')
                    if not isinstance(relations, list) or len(relations) == 0:
                        print('  - none')
                    else:
                        for rel in relations:
                            from_name = rel.get('fromName') or rel.get('from', {}).get('id', 'unknown')
                            to_name = rel.get('toName') or rel.get('to', {}).get('id', 'unknown')

                            if direction == 'FROM' and not rel.get('fromName'):
                                from_name = device_name
                            if direction == 'TO' and not rel.get('toName'):
                                to_name = device_name

                            rel_type = rel.get('type', 'unknown')
                            print(f'  - {from_name} --[{rel_type}]--> {to_name}')

    if thingsboard_mode and args.fake_telemetry:
        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)
        tb_api.fake_telemetry()

    if thingsboard_mode and args.device_profile_list:
        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)
        device_profiles = tb_api.get_device_profile_list()
        if args.verbose:
            json_str = json.dumps(device_profiles, indent=4)
            print(json_str)
        else:
            print('Available device profiles:')
            for dp in device_profiles['data']:
                print(f'  - {dp["name"]}')
        sys.exit(0)

    if chirpstack_mode and args.device_profile_list:
        cs_api = ChirpStackAPI()
        device_profiles = cs_api.get_device_profile_list()
        if args.verbose:
            json_str = json.dumps(device_profiles, indent=4)
            print(json_str)
        else:
            print('Available device profiles:')
            for dp in device_profiles['result']:
                print(f'  - {dp["name"]}')

    if chirpstack_mode and args.application_list:
        cs_api = ChirpStackAPI()
        application_list = cs_api.get_application_list()
        if args.verbose:
            json_str = json.dumps(application_list, indent=4)
            print(json_str)
        else:
            print('Available applications:')
            for app in application_list['result']:
                print(f'  - {app["name"]}')

    if chirpstack_mode and args.delete_application:
        cs_api = ChirpStackAPI()
        cs_api.delete_application(args.delete_application)

    if sensor_config is not None:
        data = parse_dragino_config(sensor_config)
        json_str = json.dumps(data, indent=4)
        print(json_str)

    if args.create_sensor_architecture:
        if args.name is None:
            print('Please provide a name for the sensor architecture with --name')
            sys.exit(1)
        if args.profile is None:
            print('Please provide a profile for the sensor architecture with --profile')
            sys.exit(1)
        if args.doc is None:
            print('Please provide a description for the sensor architecture with --description "description here"')
            sys.exit(1)
        if args.json is None:
            print('Please provide a json file for the sensor architecture with --json "file.json"')
            sys.exit(1)
        create_sensor_architecture_procedure(user, password, args.json, args.name, args.profile, args.doc, force=args.force)

    if args.delete_architecture:
        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)
        tb_api.delete_device(args.delete_architecture)
        cs_api = ChirpStackAPI()
        cs_api.delete_application(args.delete_architecture+'-app')

    if thingsboard_mode and args.create_all_devices is not None:

        type_profil_map = {
            "Humidity" : "DRAGINO-SE01-LB",
            "valve" : "VALVE",
            "Flow" : "DRAGINO-SW3L-LB",
            "Pressure" : "DRAGINO-PS-LB",
            "Turbidity" : "DRAGINO-WQS-LB",
            "Ultrasonic" : "DRAGINO-DDS20-LB",
            "Wazigate" : "WAZIGATE"
        }

        created_devices = []
        file = args.create_all_devices

        tb_api = ThingsBoardAPI()
        tb_api.connect(user=user, password=password)

        print(f'- creating all thingsboard devices from {file}')
        with open(file, newline='', encoding="utf-8") as f:
            reader = csv.DictReader(f,delimiter=",")
            for row in reader:
                device_name = row['Nom']

                if args.delete:
                    print(f'- deleting device "{device_name}"')
                    tb_api.delete_device(device_name)
                    continue

                device_type = row['Type']
                device_lieu = row['Lieu']
                device_champs = row['Champs']

                # check whether the name is unique
                if any(d['name'] == device_name for d in created_devices):
                    print(f'- [Fatal error] duplicate device name "{device_name}"')
                    continue

                device_profile = None
                for key in type_profil_map:
                    if device_type.lower() == key.lower():
                        device_profile = type_profil_map[key]
                        break

                if device_profile is None:
                    print(f'- [Fatal error] unknown device type "{device_type}" for device "{device_name}"')
                    continue

                if device_profile == "WAZIGATE":
                    print(f'- skipping device "{device_name}" of type WAZIGATE')
                    continue

                print(f'- creating device "{device_name}" with profile "{device_profile}" and label "{device_lieu} - {device_champs}"')
                device = "TODO"

                # check if device already exists
                device = tb_api.get_device_by_name(device_name)
                if device is not None:
                    if args.force:
                        print(f'  -- deleting existing {device_name} if any')
                        tb_api.delete_device(device_name)
                    else:
                        print(f'  - device "{device_name}" already exists, I skip it')
                        continue

                print(' - creating device')
                device = tb_api.create_device(name=device_name,
                                              type="default",
                                              customer=None,
                                              device_profile_name=device_profile, 
                                              label=f"{device_lieu}/{device_champs}")

                created_devices.append({
                    "name": device_name,
                    "profile": device_profile,
                    "type": device_type,
                    "lieu": device_lieu,
                    "champs": device_champs,
                    "device": device
                })

        if not args.delete:
            print(f'- created {len(created_devices)} devices')
        
        os.makedirs("sensor_management_data", exist_ok=True)
        with open("sensor_management_data/thingsboard_devices.json", "w") as f_devices:
            json.dump(created_devices, f_devices, indent=4)

    if args.test:
        cs_api = ChirpStackAPI()
        device_profile_id = cs_api.get_device_profile_id_by_name("DRAGINO-PS-LB")
        print(f'Device profile id: {device_profile_id}')




