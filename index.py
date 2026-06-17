# app.py - Untuk deployment di Vercel
from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import requests
import time
import logging
import random
import base64
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import sys
import urllib3
from datetime import datetime
import os

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
import warnings
warnings.filterwarnings("ignore")

# Try to import MajorLoginRes_pb2, but don't fail if it's not available
MajorLoginRes_pb2 = None
try:
    import MajorLoginRes_pb2 as MajorLoginRes_pb2_module
    MajorLoginRes_pb2 = MajorLoginRes_pb2_module
    print("✅ MajorLoginRes_pb2 imported successfully")
except ImportError as e:
    print(f"⚠️ Warning: MajorLoginRes_pb2 not found: {e}")
    class _FallbackMajorLoginRes:
        def __init__(self):
            self.token = ""
        def ParseFromString(self, data):
            try:
                if isinstance(data, (bytes, bytearray)):
                    text = data.decode(errors='ignore')
                else:
                    text = str(data)
                if 'token' in text:
                    parts = text.split('token')
                    if len(parts) > 1:
                        candidate = parts[1].strip(' :=\"\'')
                        self.token = candidate.split()[0]
            except Exception:
                pass
    import types
    MajorLoginRes_pb2 = types.SimpleNamespace(MajorLoginRes=_FallbackMajorLoginRes)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

app = Flask(__name__)

# Enable CORS for Vercel deployment
CORS(app, resources={
    r"/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"],
        "expose_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True,
        "max_age": 3600
    }
})

class IndonesiaActivator:
    def __init__(self, max_workers=8, turbo_mode=True):
        self.max_workers = max_workers
        self.turbo_mode = turbo_mode
        self.request_times = []
        self.rate_limit_lock = threading.Lock()
        
        # Indonesia region configuration
        self.region = 'ID'
        self.region_config = {
            'guest_url': 'https://ffmconnect.live.gop.garenanow.com/oauth/guest/token/grant',
            'major_login_url': 'https://loginbp.ggpolarbear.com/MajorLogin',
            'get_login_data_url': 'https://clientbp.ggpolarbear.com/GetLoginData',
            'client_host': 'clientbp.ggpolarbear.com'
        }
        
        # AES key and IV
        self.key = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
        self.iv = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
        
        self.session = requests.Session()
        self.adapters = self.create_optimized_adapters()
        
        self.successful = 0
        self.failed = 0
        self.successful_accounts = []
        self.failed_accounts = []
        self.stats_lock = threading.Lock()
        self.stop_execution = False
        self.unauthorized_count = 0
        self.max_unauthorized_before_stop = 10
    
    def create_optimized_adapters(self):
        adapters = []
        configs = [
            {'pool_connections': 100, 'pool_maxsize': 100, 'max_retries': 1},
            {'pool_connections': 50, 'pool_maxsize': 50, 'max_retries': 0},
            {'pool_connections': 75, 'pool_maxsize': 75, 'max_retries': 2}
        ]
        for config in configs:
            adapter = requests.adapters.HTTPAdapter(**config)
            adapters.append(adapter)
        return adapters
    
    def rotate_adapter(self):
        adapter = random.choice(self.adapters)
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)
    
    def generate_fingerprint(self):
        user_agents = [
            'Mozilla/5.0 (Linux; Android 10; SM-G973F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Mobile Safari/537.36',
            'Mozilla/5.0 (Linux; Android 11; Pixel 5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.115 Mobile Safari/537.36',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1',
        ]
        accept_languages = ['en-US,en;q=0.9', 'en-GB,en;q=0.8', 'en-CA,en;q=0.7']
        headers = {
            'User-Agent': random.choice(user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': random.choice(accept_languages),
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': random.choice(['1', '0']),
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        self.session.headers.update(headers)
        self.rotate_adapter()
    
    def smart_rate_limit_bypass(self):
        if self.turbo_mode:
            delay = random.uniform(0.05, 0.15)
        else:
            delay = random.uniform(0.1, 0.3)
        time.sleep(delay)
        self.generate_fingerprint()
    
    def advanced_retry_strategy(self, attempt, max_attempts=3):
        if self.turbo_mode:
            base_delay = 1.5 ** attempt
        else:
            base_delay = 2 ** attempt
        jitter = random.uniform(0.8, 1.5)
        delay = base_delay * jitter
        time.sleep(delay)
    
    def encrypt_api(self, plain_text):
        try:
            plain_text = bytes.fromhex(plain_text)
            cipher = AES.new(self.key, AES.MODE_CBC, self.iv)
            cipher_text = cipher.encrypt(pad(plain_text, AES.block_size))
            return cipher_text.hex()
        except Exception as e:
            return None
    
    def parse_my_message(self, serialized_data):
        try:
            MajorLogRes = MajorLoginRes_pb2.MajorLoginRes()
            MajorLogRes.ParseFromString(serialized_data)
            jwt_token = MajorLogRes.token
            return jwt_token
        except Exception as e:
            return None
    
    def guest_token(self, uid, password):
        if self.stop_execution:
            return None, None
        
        url = self.region_config['guest_url']
        data = {
            "uid": f"{uid}",
            "password": f"{password}",
            "response_type": "token",
            "client_type": "2",
            "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
            "client_id": "100067",
        }
        max_attempts = 4 if self.turbo_mode else 3
        for attempt in range(max_attempts):
            try:
                if self.stop_execution:
                    return None, None
                self.smart_rate_limit_bypass()
                timeout = 8 if self.turbo_mode else 15
                response = self.session.post(url, data=data, timeout=timeout, verify=False)
                if response.status_code == 200:
                    data_json = response.json()
                    return data_json.get('access_token'), data_json.get('open_id')
                elif response.status_code in [400, 401, 403]:
                    if response.status_code == 401:
                        with self.stats_lock:
                            self.unauthorized_count += 1
                            if self.unauthorized_count >= self.max_unauthorized_before_stop:
                                self.stop_execution = True
                    return None, None
            except Exception as e:
                pass
            if attempt < max_attempts - 1:
                self.advanced_retry_strategy(attempt, max_attempts)
        return None, None
    
    def major_login(self, access_token, open_id):
        if self.stop_execution:
            return None
        
        url = self.region_config['major_login_url']
        headers = {
            'X-Unity-Version': '2018.4.11f1',
            'ReleaseVersion': 'OB53',
            'Content-Type': 'application/x-www-form-urlencoded',
            'X-GA': 'v1 1',
            'User-Agent': 'Dalvik/2.1.0 (Linux; U; Android 7.1.2; ASUS_Z01QD Build/QKQ1.190825.002)',
            'Host': 'loginbp.ggpolarbear.com',
            'Connection': 'Keep-Alive',
        }
        payload_template = bytes.fromhex(
            '1a13323032352d30372d33302031313a30323a3531220966726565206669726528013a07312e3131342e32422c416e64726f6964204f5320372e312e32202f204150492d323320284e32473438482f373030323530323234294a0848616e6468656c645207416e64726f69645a045749464960c00c68840772033332307a1f41524d7637205646507633204e454f4e20564d48207c2032343635207c203480019a1b8a010f416472656e6f2028544d292036343092010d4f70656e474c20455320332e319a012b476f6f676c657c31663361643662372d636562342d343934622d383730622d623164616364373230393131a2010c3139372e312e31322e313335aa0102656eb201203939366136323964626364623339363462653662363937386635643831346462ba010134c2010848616e6468656c64ca011073616d73756e6720534d2d473935354eea014066663930633037656239383135616633306134336234613966363031393531366530653463373033623434303932353136643064656661346365663531663261f00101ca0207416e64726f6964d2020457494649ca03203734323862323533646566633136343031386336303461316562626665626466e003daa907e803899b07f003bf0ff803ae088004999b078804daa9079004999b079804daa907c80403d204262f646174612f6170702f636f6d2e6474732e667265656669726574682d312f6c69622f61726de00401ea044832303837663631633139663537663261663465376665666630623234643964397c2f646174612f6170702f636f6d2e6474732e667265656669726574682d312f626173652e61706bf00403f804018a050233329a050a32303139313138363933a80503b205094f70656e474c455332b805ff7fc00504e005dac901ea0507616e64726f6964f2055c4b71734854394748625876574c6668437950416c52526873626d43676542557562555551317375746d525536634e30524f3751453141486e496474385963784d614c575437636d4851322b7374745279377830663935542b6456593d8806019006019a060134a2060134b2061e40001147550d0c074f530b4d5c584d57416657545a065f2a091d6a0d5033'
        )
        OLD_OPEN_ID = b"996a629dbcdb3964be6b6978f5d814db"
        OLD_ACCESS_TOKEN = b"ff90c07eb9815af30a43b4a9f6019516e0e4c703b44092516d0defa4cef51f2a"
        payload = payload_template.replace(OLD_OPEN_ID, open_id.encode())
        payload = payload.replace(OLD_ACCESS_TOKEN, access_token.encode())
        encrypted_payload = self.encrypt_api(payload.hex())
        if not encrypted_payload:
            return None
        final_payload = bytes.fromhex(encrypted_payload)
        max_attempts = 3
        for attempt in range(max_attempts):
            try:
                if self.stop_execution:
                    return None
                self.smart_rate_limit_bypass()
                timeout = 12 if self.turbo_mode else 18
                response = self.session.post(url, headers=headers, data=final_payload, verify=False, timeout=timeout)
                if response.status_code == 200 and len(response.content) > 0:
                    return response.content
            except Exception as e:
                pass
            if attempt < max_attempts - 1:
                self.advanced_retry_strategy(attempt, max_attempts)
        return None
    
    def get_payload_by_data(self, jwt_token, new_access_token):
        try:
            token_payload_base64 = jwt_token.split('.')[1]
            token_payload_base64 += '=' * ((4 - len(token_payload_base64) % 4) % 4)
            decoded_payload = base64.urlsafe_b64decode(token_payload_base64).decode('utf-8')
            decoded_payload = json.loads(decoded_payload)
            new_external_id = decoded_payload['external_id']
            signature_md5 = decoded_payload['signature_md5']
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            payload = bytes.fromhex(
                "1a13323032352d30372d33302031313a30323a3531220966726565206669726528013a07312e3131342e32422c416e64726f6964204f5320372e312e32202f204150492d323320284e32473438482f373030323530323234294a0848616e6468656c645207416e64726f69645a045749464960c00c68840772033332307a1f41524d7637205646507633204e454f4e20564d48207c2032343635207c203480019a1b8a010f416472656e6f2028544d292036343092010d4f70656e474c20455320332e319a012b476f6f676c657c31663361643662372d636562342d343934622d383730622d623164616364373230393131a2010c3139372e312e31322e313335aa0102656eb201203939366136323964626364623339363462653662363937386635643831346462ba010134c2010848616e6468656c64ca011073616d73756e6720534d2d473935354eea014066663930633037656239383135616633306134336234613966363031393531366530653463373033623434303932353136643064656661346365663531663261f00101ca0207416e64726f6964d2020457494649ca03203734323862323533646566633136343031386336303461316562626665626466e003daa907e803899b07f003bf0ff803ae088004999b078804daa9079004999b079804daa907c80403d204262f646174612f6170702f636f6d2e6474732e667265656669726574682d312f6c69622f61726de00401ea044832303837663631633139663537663261663465376665666630623234643964397c2f646174612f6170702f636f6d2e6474732e667265656669726574682d312f626173652e61706bf00403f804018a050233329a050a32303139313138363933a80503b205094f70656e474c455332b805ff7fc00504e005dac901ea0507616e64726f6964f2055c4b71734854394748625876574c6668437950416c52526873626d43676542557562555551317375746d525536634e30524f3751453141486e496474385963784d614c575437636d4851322b7374745279377830663935542b6456593d8806019006019a060134a2060134b2061e40001147550d0c074f530b4d5c584d57416657545a065f2a091d6a0d5033"
            )
            payload = payload.replace(b"2025-07-30 11:02:51", now.encode())
            payload = payload.replace(b"ff90c07eb9815af30a43b4a9f6019516e0e4c703b44092516d0defa4cef51f2a", new_access_token.encode("utf-8"))
            payload = payload.replace(b"996a629dbcdb3964be6b6978f5d814db", new_external_id.encode("utf-8"))
            payload = payload.replace(b"7428b253defc164018c604a1ebbfebdf", signature_md5.encode("utf-8"))
            encrypted = self.encrypt_api(payload.hex())
            if encrypted:
                return bytes.fromhex(encrypted)
            else:
                return None
        except Exception as e:
            return None
    
    def get_login_data(self, jwt_token, payload):
        if self.stop_execution:
            return False
        
        url = self.region_config['get_login_data_url']
        client_host = self.region_config['client_host']
        headers = {
            'Expect': '100-continue',
            'Authorization': f'Bearer {jwt_token}',
            'X-Unity-Version': '2018.4.11f1',
            'X-GA': 'v1 1',
            'ReleaseVersion': 'OB53',
            'Content-Type': 'application/x-www-form-urlencoded',
            'User-Agent': 'Dalvik/2.1.0 (Linux; Android 9; G011A Build/PI)',
            'Host': client_host,
            'Connection': 'close',
            'Accept-Encoding': 'gzip, deflate, br',
        }
        max_attempts = 2
        for attempt in range(max_attempts):
            try:
                if self.stop_execution:
                    return False
                self.smart_rate_limit_bypass()
                timeout = 8 if self.turbo_mode else 12
                response = self.session.post(url, headers=headers, data=payload, verify=False, timeout=timeout)
                if response.status_code == 200:
                    return True
                elif response.status_code == 401:
                    with self.stats_lock:
                        self.unauthorized_count += 1
                        if self.unauthorized_count >= self.max_unauthorized_before_stop:
                            self.stop_execution = True
                    return False
            except Exception as e:
                pass
            if attempt < max_attempts - 1:
                self.advanced_retry_strategy(attempt, max_attempts)
        return False
    
    def activate_single_account(self, account_data):
        if self.stop_execution:
            return False
        
        uid = account_data['uid']
        password = account_data['password']
        name = account_data.get('name', 'N/A')
        account_id = account_data.get('account_id', 'N/A')
        
        access_token, open_id = self.guest_token(uid, password)
        if not access_token or not open_id:
            with self.stats_lock:
                self.failed += 1
                self.failed_accounts.append({
                    'uid': uid, 'password': password, 'account_id': account_id,
                    'name': name, 'region': 'ID', 'error': 'Guest token failed'
                })
            return False
        
        major_response = self.major_login(access_token, open_id)
        if not major_response:
            with self.stats_lock:
                self.failed += 1
                self.failed_accounts.append({
                    'uid': uid, 'password': password, 'account_id': account_id,
                    'name': name, 'region': 'ID', 'error': 'MajorLogin failed'
                })
            return False
        
        jwt_token = self.parse_my_message(major_response)
        if not jwt_token:
            with self.stats_lock:
                self.failed += 1
                self.failed_accounts.append({
                    'uid': uid, 'password': password, 'account_id': account_id,
                    'name': name, 'region': 'ID', 'error': 'JWT extraction failed'
                })
            return False
        
        payload = self.get_payload_by_data(jwt_token, access_token)
        if not payload:
            with self.stats_lock:
                self.failed += 1
                self.failed_accounts.append({
                    'uid': uid, 'password': password, 'account_id': account_id,
                    'name': name, 'region': 'ID', 'error': 'Payload creation failed'
                })
            return False
        
        activation_success = self.get_login_data(jwt_token, payload)
        if activation_success:
            with self.stats_lock:
                self.successful += 1
                self.successful_accounts.append({
                    'uid': uid, 'password': password, 'account_id': account_id,
                    'name': name, 'region': 'ID', 'status': 'activated'
                })
            return True
        else:
            with self.stats_lock:
                self.failed += 1
                self.failed_accounts.append({
                    'uid': uid, 'password': password, 'account_id': account_id,
                    'name': name, 'region': 'ID', 'error': 'GetLoginData failed'
                })
            return False
    
    def process_accounts(self, accounts):
        total = len(accounts)
        
        self.stop_execution = False
        self.unauthorized_count = 0
        self.successful = 0
        self.failed = 0
        self.successful_accounts = []
        self.failed_accounts = []
        
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="ID") as executor:
            future_to_account = {executor.submit(self.activate_single_account, acc): acc for acc in accounts}
            completed = 0
            for future in as_completed(future_to_account):
                if self.stop_execution:
                    executor.shutdown(wait=False)
                    break
                completed += 1
        
        total_time = time.time() - start_time
        return self.successful, self.failed, total_time

# Global activator instance
activator = IndonesiaActivator(max_workers=8, turbo_mode=True)

@app.route('/activate', methods=['GET', 'POST', 'OPTIONS'])
def activate_accounts():
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'OK'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,POST,OPTIONS')
        return response
    
    try:
        accounts = []
        
        if request.method == 'GET':
            uid = request.args.get('uid')
            password = request.args.get('password')
            name = request.args.get('name', 'Unknown')
            
            if not uid or not password:
                return jsonify({
                    'error': 'Please provide "uid" and "password" as query parameters',
                    'example': '/activate?uid=1234567890&password=password123'
                }), 400
            
            accounts.append({
                'uid': str(uid),
                'password': str(password),
                'name': str(name),
                'account_id': request.args.get('account_id', 'N/A')
            })
        
        elif request.method == 'POST':
            data = request.get_json()
            
            if not data:
                return jsonify({
                    'error': 'Invalid request. Please provide JSON body'
                }), 400
            
            if 'accounts' in data:
                if not isinstance(data['accounts'], list):
                    return jsonify({
                        'error': '"accounts" must be an array'
                    }), 400
                
                for acc in data['accounts']:
                    if 'uid' in acc and 'password' in acc:
                        accounts.append({
                            'uid': str(acc['uid']),
                            'password': str(acc['password']),
                            'name': acc.get('name', 'Unknown'),
                            'account_id': acc.get('account_id', 'N/A')
                        })
                    else:
                        return jsonify({
                            'error': 'Each account must have "uid" and "password" fields'
                        }), 400
            
            elif 'uid' in data and 'password' in data:
                accounts.append({
                    'uid': str(data['uid']),
                    'password': str(data['password']),
                    'name': data.get('name', 'Unknown'),
                    'account_id': data.get('account_id', 'N/A')
                })
            else:
                return jsonify({
                    'error': 'Invalid request. Provide "accounts" array or "uid" and "password" fields'
                }), 400
        
        successful, failed, total_time = activator.process_accounts(accounts)
        
        response = {
            'status': 'completed',
            'region': 'ID',
            'total_accounts': len(accounts),
            'successful': successful,
            'failed': failed,
            'success_rate': f"{(successful/len(accounts))*100:.1f}%" if len(accounts) > 0 else "0%",
            'total_time': f"{total_time:.2f} seconds",
            'accounts_per_second': f"{len(accounts)/total_time:.2f}" if total_time > 0 else "0",
            'results': {
                'successful_accounts': activator.successful_accounts,
                'failed_accounts': activator.failed_accounts
            }
        }
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({
            'error': f'Internal server error: {str(e)}'
        }), 500

@app.route('/activate/single', methods=['GET', 'POST', 'OPTIONS'])
def activate_single_account():
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'OK'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,POST,OPTIONS')
        return response
    
    try:
        uid = None
        password = None
        name = 'Unknown'
        account_id = 'N/A'
        
        if request.method == 'GET':
            uid = request.args.get('uid')
            password = request.args.get('password')
            name = request.args.get('name', 'Unknown')
            account_id = request.args.get('account_id', 'N/A')
        
        elif request.method == 'POST':
            data = request.get_json()
            if data:
                uid = data.get('uid')
                password = data.get('password')
                name = data.get('name', 'Unknown')
                account_id = data.get('account_id', 'N/A')
        
        if not uid or not password:
            return jsonify({
                'error': 'Please provide "uid" and "password"',
                'example_get': '/activate/single?uid=1234567890&password=password123',
                'example_post': '{"uid": "1234567890", "password": "password123"}'
            }), 400
        
        account = {
            'uid': str(uid),
            'password': str(password),
            'name': str(name),
            'account_id': str(account_id)
        }
        
        single_activator = IndonesiaActivator(max_workers=1, turbo_mode=True)
        success = single_activator.activate_single_account(account)
        
        if success:
            response = {
                'status': 'success',
                'region': 'ID',
                'account': account,
                'message': 'Account activated successfully!',
                'result': single_activator.successful_accounts[0] if single_activator.successful_accounts else None
            }
            return jsonify(response), 200
        else:
            response = {
                'status': 'failed',
                'region': 'ID',
                'account': account,
                'message': 'Activation failed',
                'error': single_activator.failed_accounts[0] if single_activator.failed_accounts else 'Unknown error'
            }
            return jsonify(response), 400
        
    except Exception as e:
        return jsonify({
            'error': f'Internal server error: {str(e)}'
        }), 500

@app.route('/health', methods=['GET', 'OPTIONS'])
def health_check():
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'OK'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,OPTIONS')
        return response
    
    return jsonify({
        'status': 'healthy',
        'region': 'ID',
        'service': 'Indonesia Activator API',
        'version': '1.0',
        'deployment': 'Vercel'
    }), 200

@app.route('/status', methods=['GET', 'OPTIONS'])
def get_status():
    if request.method == 'OPTIONS':
        response = jsonify({'message': 'OK'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,OPTIONS')
        return response
    
    return jsonify({
        'region': 'ID',
        'max_workers': activator.max_workers,
        'turbo_mode': activator.turbo_mode,
        'successful': activator.successful,
        'failed': activator.failed,
        'stop_execution': activator.stop_execution
    }), 200

# For Vercel serverless deployment
@app.route('/')
def index():
    return '''
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>404 Not Found</title>
    <!-- Font Awesome 6 -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0-beta3/css/all.min.css" />
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            background: #0a0c16;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 2rem;
            position: relative;
            overflow: hidden;
        }

        /* Background gradasi gelap dengan efek */
        .bg-glow {
            position: fixed;
            top: -20%;
            left: -10%;
            width: 70%;
            height: 70%;
            background: radial-gradient(circle, rgba(60, 120, 255, 0.12), transparent 70%);
            filter: blur(100px);
            z-index: 0;
            animation: glowMove 15s ease-in-out infinite alternate;
        }

        .bg-glow-2 {
            position: fixed;
            bottom: -20%;
            right: -10%;
            width: 70%;
            height: 70%;
            background: radial-gradient(circle, rgba(180, 60, 255, 0.10), transparent 70%);
            filter: blur(100px);
            z-index: 0;
            animation: glowMove2 18s ease-in-out infinite alternate;
        }

        @keyframes glowMove {
            0% { transform: translate(0, 0) scale(1); }
            100% { transform: translate(10%, 8%) scale(1.3); }
        }

        @keyframes glowMove2 {
            0% { transform: translate(0, 0) scale(1); }
            100% { transform: translate(-8%, -10%) scale(1.4); }
        }

        /* Container utama */
        .error-container {
            position: relative;
            z-index: 10;
            max-width: 820px;
            width: 100%;
            background: rgba(14, 18, 32, 0.65);
            backdrop-filter: blur(16px) saturate(180%);
            -webkit-backdrop-filter: blur(16px) saturate(180%);
            border-radius: 56px;
            padding: 3.5rem 3rem 2.8rem;
            box-shadow: 0 40px 80px -30px rgba(0, 0, 0, 0.9), 0 0 0 1px rgba(255, 255, 255, 0.04) inset;
            border: 1px solid rgba(255, 255, 255, 0.04);
            text-align: center;
            transition: transform 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
        }

        .error-container:hover {
            transform: scale(1.01);
        }

        /* ===== ANGKA 404 - SUPER BESAR & JELAS ===== */
        .error-code {
            font-size: 11rem;
            font-weight: 900;
            line-height: 1;
            letter-spacing: -6px;
            background: linear-gradient(145deg, #6ea8ff, #a78aff, #ff7eb3);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            text-shadow: 0 0 60px rgba(100, 140, 255, 0.25), 0 0 120px rgba(160, 100, 255, 0.15);
            animation: float404 4s ease-in-out infinite;
            display: block;
            position: relative;
            margin-bottom: 0.2rem;
            user-select: none;
        }

        /* Efek bayangan tebal di belakang angka biar makin keliatan */
        .error-code::after {
            content: "404";
            position: absolute;
            top: 8px;
            left: 8px;
            background: linear-gradient(145deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01));
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            z-index: -1;
            filter: blur(12px);
            opacity: 0.4;
            animation: shadowFloat 4s ease-in-out infinite;
        }

        @keyframes float404 {
            0% { transform: translateY(0px) scale(1); }
            50% { transform: translateY(-14px) scale(1.02); }
            100% { transform: translateY(0px) scale(1); }
        }

        @keyframes shadowFloat {
            0% { transform: translate(8px, 8px) scale(1); }
            50% { transform: translate(8px, -6px) scale(1.02); }
            100% { transform: translate(8px, 8px) scale(1); }
        }

        /* Efek garis bawah glow di angka */
        .error-code::before {
            content: '';
            position: absolute;
            bottom: -6px;
            left: 50%;
            transform: translateX(-50%);
            width: 70%;
            height: 4px;
            background: linear-gradient(90deg, transparent, rgba(120, 180, 255, 0.4), rgba(200, 130, 255, 0.4), transparent);
            border-radius: 10px;
            filter: blur(3px);
            animation: lineGlow 3s ease-in-out infinite alternate;
        }

        @keyframes lineGlow {
            0% { width: 40%; opacity: 0.4; }
            100% { width: 80%; opacity: 0.9; }
        }

        /* Efek partikel kecil di sekitar angka */
        .glow-particles {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            width: 100%;
            height: 100%;
            pointer-events: none;
            z-index: -1;
        }

        .glow-particles span {
            position: absolute;
            width: 8px;
            height: 8px;
            background: radial-gradient(circle, rgba(130, 180, 255, 0.3), transparent);
            border-radius: 50%;
            filter: blur(4px);
            animation: particleOrbit 8s infinite alternate ease-in-out;
        }

        .glow-particles span:nth-child(1) { top: 10%; left: 5%; animation-duration: 7s; }
        .glow-particles span:nth-child(2) { top: 15%; right: 8%; animation-duration: 9s; }
        .glow-particles span:nth-child(3) { bottom: 20%; left: 12%; animation-duration: 11s; }
        .glow-particles span:nth-child(4) { bottom: 15%; right: 10%; animation-duration: 8s; }
        .glow-particles span:nth-child(5) { top: 45%; left: -2%; animation-duration: 10s; }
        .glow-particles span:nth-child(6) { top: 40%; right: -2%; animation-duration: 6s; }

        @keyframes particleOrbit {
            0% { transform: translate(0, 0) scale(0.5); opacity: 0.2; }
            100% { transform: translate(20px, -30px) scale(1.8); opacity: 0.7; }
        }

        /* Judul & deskripsi */
        .title {
            font-size: 2.2rem;
            font-weight: 700;
            color: #f0f4ff;
            margin-top: 0.8rem;
            letter-spacing: -0.5px;
            background: linear-gradient(180deg, #ffffff, #b8ccff);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }

        .subtitle {
            font-size: 1.1rem;
            color: rgba(200, 215, 255, 0.65);
            margin: 0.6rem 0 2rem 0;
            font-weight: 300;
            line-height: 1.7;
            max-width: 460px;
            margin-left: auto;
            margin-right: auto;
        }

        /* Tombol */
        .btn-group {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 1rem;
            margin-top: 0.5rem;
        }

        .btn {
            display: inline-flex;
            align-items: center;
            gap: 0.7rem;
            padding: 0.9rem 2.4rem;
            border-radius: 60px;
            background: rgba(255, 255, 255, 0.04);
            backdrop-filter: blur(4px);
            border: 1px solid rgba(255, 255, 255, 0.06);
            color: #eef3ff;
            font-weight: 500;
            font-size: 1rem;
            text-decoration: none;
            transition: all 0.3s ease;
            box-shadow: 0 8px 24px -10px rgba(0, 0, 0, 0.5);
            cursor: pointer;
        }

        .btn-primary {
            background: linear-gradient(145deg, #3b7bff, #6a4bff);
            border: none;
            color: white;
            box-shadow: 0 8px 32px -8px rgba(60, 100, 255, 0.45);
        }

        .btn-primary:hover {
            transform: translateY(-4px) scale(1.03);
            box-shadow: 0 14px 44px -8px rgba(60, 100, 255, 0.65);
            background: linear-gradient(145deg, #4f8aff, #7a5aff);
        }

        .btn-primary:hover i {
            transform: translateX(5px);
        }

        .btn-outline {
            border: 1px solid rgba(255, 255, 255, 0.12);
            background: rgba(255, 255, 255, 0.02);
        }

        .btn-outline:hover {
            background: rgba(255, 255, 255, 0.08);
            border-color: rgba(255, 255, 255, 0.25);
            transform: translateY(-4px);
        }

        /* Copyright */
        .copyright {
            margin-top: 2.8rem;
            font-size: 0.9rem;
            color: rgba(180, 195, 255, 0.3);
            border-top: 1px solid rgba(255, 255, 255, 0.03);
            padding-top: 1.8rem;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.6rem;
            flex-wrap: wrap;
            font-weight: 300;
        }

        .copyright i.fa-heart {
            color: rgba(255, 100, 150, 0.5);
            animation: heartBeat 2s infinite;
        }

        @keyframes heartBeat {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.25); color: rgba(255, 70, 130, 0.8); }
        }

        .copyright strong {
            font-weight: 700;
            background: linear-gradient(135deg, #a0c0ff, #d4a0ff);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            letter-spacing: 0.5px;
        }

        /* Responsive */
        @media (max-width: 600px) {
            .error-container { padding: 2rem 1.5rem; border-radius: 36px; }
            .error-code { font-size: 7rem; letter-spacing: -4px; }
            .title { font-size: 1.7rem; }
            .subtitle { font-size: 0.95rem; }
            .btn { padding: 0.7rem 1.6rem; font-size: 0.9rem; }
            .error-code::before { width: 50%; }
        }

        @media (max-width: 420px) {
            .error-code { font-size: 5.2rem; letter-spacing: -2px; }
            .error-container { padding: 1.5rem 1rem; }
        }
    </style>
</head>
<body>
    <!-- Background glow -->
    <div class="bg-glow"></div>
    <div class="bg-glow-2"></div>

    <!-- Main 404 -->
    <div class="error-container">
        <!-- Angka 404 - SUPER JELAS & BESAR -->
        <div class="error-code" aria-label="404">
            404
            <!-- Partikel dekoratif di sekitar angka -->
            <div class="glow-particles">
                <span></span><span></span><span></span>
                <span></span><span></span><span></span>
            </div>
        </div>

        <h1 class="title">Halaman Tidak Ditemukan</h1>
        <p class="subtitle">
            Sepertinya halaman yang kamu cari menghilang entah ke mana. 
            Jangan khawatir, kami siap membantumu kembali.
        </p>

        <!-- Tombol -->
        <div class="btn-group">
            <a href="https://convertgaminguid.xyz" class="btn btn-primary">
                <i class="fas fa-arrow-left"></i> Kembali
            </a>
            <a href="wa.me/6283165540896" class="btn btn-outline">
                <i class="fas fa-life-ring"></i> Bantuan
            </a>
        </div>

        <!-- Copyright DitzzXpoit -->
        <div class="copyright">
            <i class="fas fa-heart"></i>
            <span>© 2026</span>
            <strong>DitzzXpoit</strong>
            <span style="opacity:0.4;">•</span>
            <span style="opacity:0.5;">404 Not Found</span>
        </div>
    </div>

    <script>
        (function() {
            // Efek interaksi sederhana
            const container = document.querySelector('.error-container');
            container.addEventListener('click', function(e) {
                if (e.target.closest('a')) return;
                this.style.transition = 'transform 0.12s ease';
                this.style.transform = 'scale(0.97)';
                setTimeout(() => {
                    this.style.transform = 'scale(1)';
                }, 130);
            });

            console.log('%c🔥 DitzzXpoit | 404 Modern', 'font-size:20px; font-weight:bold; color:#6ea8ff;');
            console.log('%cAngka 404 tampil super jelas!', 'font-size:14px; color:#b8ccff;');
        })();
    </script>
</body>
</html>'''

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization,X-Requested-With')
    response.headers.add('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    return response

# Vercel requires the app to be exported as 'app'
# This is already done above with app = Flask(__name__)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)