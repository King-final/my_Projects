#!/usr/bin/env python3
"""
A2006hacker - Advanced Multi-threaded Port Scanner v2.0
Professional penetration testing tool for port enumeration, service fingerprinting,
and banner grabbing. Optimized for red team operations and vulnerability assessment.
"""

import socket
import threading
import argparse
import sys
import time
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
import textwrap
from pathlib import Path

class A2006hacker:
    def __init__(self, target, ports, timeout=1.0, threads=200, verbose=False, output=None):
        self.target = target
        self.ports = ports
        self.timeout = timeout
        self.threads = min(threads, 1000)
        self.verbose = verbose
        self.output = output
        self.open_ports = []
        self.results_lock = threading.Lock()
        self.start_time = None
        self.target_ip = None
        
    def print_banner(self):
        """Display A2006hacker banner"""
        raw_banner = r'''
 mm      mmmmm                          mmmm    mm    mm     mm        mmmm   mm   mmm  mmmmmmmm  mmmmmm   
####    #""""##m                       ##"""#   ##    ##    ####     ##""""#  ##  ##"   ##""""""  ##""""## 
####          ##   m####m    m####m   ## mmm    ##    ##    ####    ##"       ##m##     ##        ##    ## 
##  ##       m#"   ##"  "##  ##"  "##  ###""##m  ########   ##  ##   ##        #####     #######   #######  
######     m#"     ##    ##  ##    ##  ##    ##  ##    ##   ######   ##m       ##  ##m   ##        ##  "##m 
m##  ##m  m##mmmmm  "##mm##"  "##mm##"  "##mm##"  ##    ##  m##  ##m   ##mmmm#  ##   ##m  ##mmmmmm  ##    ## 
""    ""  """"""""    """"      """"      """"    ""    ""  ""    ""     """"   ""    ""  """"""""  ""    ""
'''
        banner = textwrap.dedent(raw_banner)
        print(banner)
        print()
        print(f"[*] Target: {self.target}")
        print(f"[*] Resolved IP: {self.target_ip or 'Pending...'}")
        print(f"[*] Ports: {len(self.ports)} total")
        print(f"[*] Timeout: {self.timeout}s | Max Threads: {self.threads}")
        if self.output:
            print(f"[*] Output: {self.output}")
        print("=" * 80)
        
    def resolve_target(self):
        """Resolve hostname to IP with validation"""
        try:
            self.target_ip = socket.gethostbyname(self.target)
            if self.verbose:
                print(f"[+] Resolved {self.target} -> {self.target_ip}")
            return self.target_ip
        except socket.gaierror as e:
            print(f"[-] DNS resolution failed: {e}")
            sys.exit(1)
    
    def scan_port(self, port):
        """Advanced port scanning with service detection and banner grabbing"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            result = sock.connect_ex((self.target_ip, port))
            
            if result == 0:
                service = self.get_service_name(port)
                banner_data = self.get_banner(port, sock)
                sock.close()
                
                result_data = {
                    'port': port,
                    'service': service,
                    'state': 'open',
                    'banner': banner_data.get('banner', ''),
                    'product': banner_data.get('product', 'unknown')
                }
                
                with self.results_lock:
                    self.open_ports.append(result_data)
                    
                status = f"[+] {port}/tcp open {service}"
                if self.verbose and banner_data.get('banner'):
                    status += f" | {banner_data['product']}"
                print(status)
            sock.close()
                
        except Exception:
            pass
    
    def get_service_name(self, port):
        """Enhanced service detection with common ports database"""
        common_services = {
            21: 'ftp', 22: 'ssh', 23: 'telnet', 25: 'smtp', 53: 'domain',
            80: 'http', 110: 'pop3', 111: 'rpcbind', 135: 'msrpc', 139: 'netbios-ssn',
            143: 'imap', 443: 'https', 993: 'imaps', 995: 'pop3s', 1723: 'pptp',
            3306: 'mysql', 3389: 'ms-wbt-server', 5432: 'postgresql', 5900: 'vnc',
            8080: 'http-proxy', 8443: 'https-alt', 9100: 'jetdirect', 9200: 'elasticsearch',
            11211: 'memcached', 27017: 'mongodb'
        }
        return common_services.get(port, 'unknown')
    
    def get_banner(self, port, sock):
        """Advanced banner grabbing with product detection"""
        banners = {
            80: b'GET / HTTP/1.0\r\n\r\n',
            443: b'GET / HTTP/1.0\r\nHost: test\r\n\r\n',
            22: b'SSH-2.0-',
            21: b'USER anonymous\r\n',
            25: b'EHLO test\r\n'
        }
        
        try:
            probe = banners.get(port, b'\r\n')
            sock.settimeout(3.0)
            sock.send(probe)
            response = sock.recv(2048).decode('utf-8', errors='ignore').strip()
            
            # Basic product detection
            product = 'unknown'
            if 'Apache' in response:
                product = 'Apache'
            elif 'nginx' in response:
                product = 'nginx'
            elif 'IIS' in response:
                product = 'IIS'
            elif response.startswith('SSH-'):
                product = 'OpenSSH'
            
            return {'banner': response[:150], 'product': product}
        except:
            return {'banner': '', 'product': 'no-banner'}
        finally:
            sock.close()
    
    def scan(self):
        """Execute full port scan"""
        self.print_banner()
        self.resolve_target()
        self.start_time = time.time()
        
        print(f"[*] Scan started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"[*] Progress: Scanning {len(self.ports)} ports...")
        
        with ThreadPoolExecutor(max_workers=self.threads) as executor:
            executor.map(self.scan_port, self.ports)
        
        self.display_results()
    
    def display_results(self):
        """Display comprehensive results with JSON export"""
        end_time = time.time()
        duration = end_time - self.start_time
        
        print("\n" + "=" * 80)
        print(f"[*] Scan completed: {duration:.2f}s ({len(self.open_ports)}/{len(self.ports)} ports open)")
        print(f"[*] Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if self.open_ports:
            print(f"\n[+] Open ports ({len(self.open_ports)}):")
            print("-" * 60)
            for result in sorted(self.open_ports, key=lambda x: x['port']):
                line = f"  {result['port']}/tcp  {result['service']:12}  {result['product']}"
                if result['banner']:
                    line += f"  | {result['banner'][:60]}"
                print(line)
            
            # JSON export
            self.export_json()
        else:
            print("\n[-] No open ports discovered")
        
        print("=" * 80)
    
    def export_json(self):
        """Export results to JSON file"""
        results = {
            'target': self.target,
            'ip': self.target_ip,
            'scan_date': datetime.now().isoformat(),
            'duration': round(self.start_time, 2),
            'total_ports': len(self.ports),
            'open_ports': self.open_ports
        }
        
        if self.output:
            filename = self.output
        else:
            filename = f"a2006hacker_{self.target_ip}_{int(time.time())}.json"
        
        try:
            with open(filename, 'w') as f:
                json.dump(results, f, indent=2)
            print(f"[+] Results exported: {filename}")
        except Exception as e:
            print(f"[-] Export failed: {e}")

def parse_ports(port_arg):
    """Parse flexible port specifications"""
    ports = set()
    for part in port_arg.split(','):
        part = part.strip()
        if '-' in part:
            try:
                start, end = map(int, part.split('-'))
                ports.update(range(max(1, start), min(65536, end + 1)))
            except ValueError:
                print(f"[-] Invalid range: {part}")
                sys.exit(1)
        else:
            try:
                port = int(part)
                if 1 <= port <= 65535:
                    ports.add(port)
            except ValueError:
                print(f"[-] Invalid port: {part}")
                sys.exit(1)
    return sorted(list(ports))

def get_common_ports():
    """Top 30 common ports for quick scans"""
    return [21,22,23,25,53,80,110,111,135,139,143,443,993,995,1723,3306,3389,5432,5900,8080,8443,9100,9200,11211,27017,6379,27017,5000,3000,8000]

def main():
    parser = argparse.ArgumentParser(
        description="A2006hacker - Professional Port Scanner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s 192.168.1.1                       # Top 1000 ports
  %(prog)s scanme.nmap.org --common          # Common ports only
  %(prog)s 10.0.0.1 -p 80,443,8080 -T 500    # Custom ports/threads
  %(prog)s example.com -o results.json -v    # JSON output + verbose
        """
    )
    
    parser.add_argument("target", help="Target IP/hostname")
    parser.add_argument("-p", "--ports", default="1-1000", help="Ports (e.g. 1-1000,80,443)")
    parser.add_argument("-t", "--timeout", type=float, default=1.0, help="Timeout (s)")
    parser.add_argument("-T", "--threads", type=int, default=200, help="Max threads")
    parser.add_argument("--common", action="store_true", help="Scan common ports")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("-o", "--output", help="JSON output file")
    
    args = parser.parse_args()
    
    if not args.target:
        parser.print_help()
        sys.exit(1)
    
    ports = get_common_ports() if args.common else parse_ports(args.ports)
    
    if len(ports) > 65000:
        print("[-] Max 65k ports")
        sys.exit(1)
    
    try:
        scanner = A2006hacker(args.target, ports, args.timeout, args.threads, args.verbose, args.output)
        scanner.scan()
    except KeyboardInterrupt:
        print("\n[!] Interrupted")
        sys.exit(0)
    except Exception as e:
        print(f"[!] Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
