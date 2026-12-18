from django.db import models
from datetime import *
from django.utils.dateparse import parse_date
import os
import paramiko
import subprocess
from django.conf import settings
from django.http import JsonResponse
from django.utils.timezone import now



# Create your models here.
class Group(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name


class Type(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class Tech_Status(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class SSL_Cert_Process(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class Cert_Manager(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class Activity(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class access_statement_y_n(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class ga4_y_n(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class ga4_required(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class Website(models.Model):
    ssl_expiry_date = models.DateField(blank=True, default=None, null=True)
    ssl_expiry_date_new = models.DateField(blank=True, default=None, null=True)
    url = models.CharField('URL', blank=True, null=True, max_length=100)
    url_ip = models.GenericIPAddressField(blank=True, null=True)
    function = models.CharField('Function', blank=True, null=True, max_length=150)
    common_name = models.CharField('Common Name', blank=True, null=True, max_length=150)
    server = models.CharField('Server', blank=True, null=True, max_length=150)
    vm_ip_address = models.CharField('VM IP Address', blank=True, null=True, max_length=150)
    type = models.ForeignKey(Type, on_delete=models.CASCADE, blank=True, null=True, max_length=150)
    tech_status = models.ForeignKey(Tech_Status, on_delete=models.CASCADE, blank=True, null=True, max_length=150)
    ssl_cert_process = models.ForeignKey(SSL_Cert_Process, on_delete=models.CASCADE, blank=True, null=True, max_length=150)
    cert_manager = models.ForeignKey(Cert_Manager, on_delete=models.CASCADE, blank=True, null=True, max_length=150)
    activity = models.ForeignKey(Activity, on_delete=models.CASCADE, blank=True, null=True, max_length=150)
    vulnerability_checked = models.CharField('Vulnerability', blank=True, null=True, max_length=150)
    personal_data_held = models.CharField('Personal Data', blank=True, null=True, max_length=150)
    port = models.CharField('Port', blank=True, null=True, max_length=150)
    load_balancer = models.CharField('Load Balancer', blank=True, null=True, max_length=150)
    ours = models.CharField('Ours', blank=True, null=True, max_length=150)
    environment = models.CharField('Environment', blank=True, null=True, max_length=150)
    ssl_type = models.CharField('SSL Type', blank=True, null=True, max_length=150)
    ease_expiry = models.DateField('EASE Expiry', blank=True, null=True, max_length=150)
    application = models.CharField('Application', blank=True, null=True, max_length=150)
    restore_action = models.TextField('Restore Action', blank=True, null=True)
    ssl_certificate_action = models.TextField('SSL Certificate Action', blank=True, null=True)
    user = models.CharField('User', blank=True, null=True, max_length=50)
    major_user = models.CharField('Major User', blank=True, null=True, max_length=150)
    external_support = models.CharField('External Support', blank=True, null=True, max_length=150)
    expected_response = models.CharField('Expected Response', blank=True, null=True, max_length=150)
    handle_prefix = models.CharField('Handle Prefix', blank=True, null=True, max_length=150)
    access_statement_y_n = models.ForeignKey(access_statement_y_n, on_delete=models.CASCADE, null=True, blank=True)
    accessibility_statement = models.CharField('Accessibility Statement', blank=True, null=True, max_length=150)
    group = models.ForeignKey(Group, on_delete=models.CASCADE, null=True, blank=True)
    notes = models.TextField('Notes', blank=True, null=True)
    calc_ping_field = models.CharField('Field for ping', blank=True, null=True, max_length=50)
    ga4_required = models.ForeignKey(ga4_required, on_delete=models.CASCADE, null=True, blank=True)
    ga4_y_n = models.ForeignKey(ga4_y_n, on_delete=models.CASCADE, null=True, blank=True)
    ga4_notes = models.TextField('GA4 Notes', blank=True, null=True)
    ga4_path = models.TextField('GA4 path', blank=True, null=True)
    ssl_certificate_provider = models.CharField(
        "SSL Certificate Provider",
        blank=True,
        null=True,
        max_length=255
    )
    url_access_scope = models.CharField(
        "URL Access Scope",
        max_length=20,
        choices=[
            ("GLOBAL", "Global"),
            ("EDLAN_ONLY", "EdLan-only"),
            ("EDLAN_CUSTOMER", "EdLan + customer"),
        ],
        blank=True,
        null=True,
    )

    url_access_scope_manual = models.BooleanField(
        default=False
    )
    HTTP_STATUS_CHOICES = [
        ("OK", "OK"),
        ("BLOCKED", "BLOCKED"),
        ("REDIRECT", "REDIRECT"),
        ("OFFLINE", "OFFLINE"),
        ("SSL_ERROR", "SSL ERROR"),
        ("ERROR", "ERROR"),
    ]

    http_check_status = models.CharField(
        "HTTP Check Status",
        max_length=20,
        choices=HTTP_STATUS_CHOICES,
        blank=True,
        null=True,
    )

    http_status_code = models.IntegerField(
        "HTTP Status Code",
        blank=True,
        null=True,
    )

    response_time_ms = models.IntegerField(
        "Response Time ms",
        blank=True,
        null=True,
    )

    last_checked = models.DateTimeField(
        "Last Checked",
        blank=True,
        null=True,
    )

    last_error = models.TextField(
        "Last Error",
        blank=True,
        null=True,
    )

    def __str__(self):
        return self.url

    @property
    def ssl_expiration(self):
        type_str = getattr(self.type, 'name', None)  # adjust 'name' as needed
        if not type_str or type_str.strip().upper() != "SITE":
            return None

        cmd = (
            f'echo | openssl s_client -connect {self.common_name}:443 '
            f'-servername {self.common_name} 2>/dev/null | '
            'openssl x509 -noout -enddate'
        )

        try:
            result = subprocess.check_output(cmd, shell=True).decode().strip()
            # result = "notAfter=Jan 20 12:00:00 2026 GMT"

            if result.startswith("notAfter="):
                result = result.replace("notAfter=", "")

            # Convert to Python date
            dt = datetime.strptime(result, "%b %d %H:%M:%S %Y %Z").date()
            return dt
        except Exception:
            return None

    def get_calc_ping_field(self):
        hostname = self.url
        response = os.system('ping -c 1 ' + hostname)
        return response

    def save_calc_ping_field(self, *args, **kwargs):
        self.calc_ping_field = self.get_calc_ping_field()
        super(Website, self).save(*args, **kwargs)


    def ssl_exp_date_year_month(self):
        date_ssl= self.ssl_expiry_date.strftime("%Y/%B")
        current_datetime_now = datetime.now()
        current_datetime_now_tostring = current_datetime_now.strftime("%Y/%B")
        if date_ssl == current_datetime_now_tostring:
            return "Yes"
        else:
            return "No"

    @property
    def tech_status_light(self):
        return str(self.tech_status)

    @property
    def ga4_y_n_light(self):
        return str(self.ga4_y_n)

    @property
    def ga4_required_light(self):
        return str(self.ga4_required)

    @property
    def cert_manager_light(self):
        return str(self.cert_manager)

    @property
    def dns_ip_address(self):
        resoult = ""
        if self.load_balancer == "No":
            resoult = self.vm_ip_address
        else:
            return resoult
        return resoult

    @property
    def vm_network_status(self):
        resoult = ""
        vm_ip_address_str = str(self.vm_ip_address)
        if "129." in vm_ip_address_str:
            resoult = "PUBLIC"
        elif "192." in vm_ip_address_str:
            resoult = "PRIVATE"
        else:
            pass
        return resoult


    @property
    def dns_network_status(self):
        resoult = ""
        vm_ip_address_str = str(self.vm_ip_address)
        if "129." in vm_ip_address_str:
            resoult = "PUBLIC"
        elif "192." or "10." in vm_ip_address_str:
            resoult = "PRIVATE"
        else:
            pass
        return resoult



class vm_type(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class vm_status(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class Vm(models.Model):
    hostname = models.CharField('Hostname', blank=True, null=True, max_length=150)
    ip_address = models.CharField('IP Address', blank=True, null=True, max_length=150)
    application = models.CharField('Application', blank=True, null=True, max_length=150)
    vm_type = models.ForeignKey(vm_type, on_delete=models.CASCADE, blank=True, null=True, max_length=150)
    vm_status = models.ForeignKey(vm_status, on_delete=models.CASCADE, blank=True, null=True, max_length=150)
    ssh_in_lp = models.CharField('SSH in LP', blank=True, null=True, max_length=150)
    puppet_controlled = models.CharField('Puppet Controlled', blank=True, null=True, max_length=150)
    data_centre = models.CharField('Data Centre', blank=True, null=True, max_length=150)
    poodle_checked = models.CharField('Poodle Checked', blank=True, null=True, max_length=150)
    log4shell_risk = models.CharField('Log for shell risk', blank=True, null=True, max_length=150)
    trace_risk = models.CharField('Trace Risk', blank=True, null=True, max_length=150)
    httpd_last_patch = models.DateField('HTTPD Last patch', blank=True, null=True, max_length=150)
    os_centos_assumed = models.CharField('OS (CENTOS assumed)', blank=True, null=True, max_length=150)
    httpd = models.CharField('HTTPD', blank=True, null=True, max_length=150)
    tomcat = models.CharField('Tomcat', blank=True, null=True, max_length=150)
    nginx = models.CharField('NGINX', blank=True, null=True, max_length=150)
    ram = models.CharField('RAM', blank=True, null=True, max_length=150)
    cpu = models.CharField('CPU', blank=True, null=True, max_length=150)
    db = models.CharField('DB', blank=True, null=True, max_length=150)
    php = models.CharField('PHP', blank=True, null=True, max_length=150)
    java = models.CharField('Java', blank=True, null=True, max_length=150)
    vm_storage = models.CharField('VM Storage', blank=True, null=True, max_length=150)
    special_mounts = models.CharField('Special Mounts', blank=True, null=True, max_length=150)
    python = models.CharField('Python', blank=True, null=True, max_length=150)
    npm = models.CharField('NPM', blank=True, null=True, max_length=150)
    shibboleth = models.CharField('NPM', blank=True, null=True, max_length=150)
    ssl = models.CharField('SSL', blank=True, null=True, max_length=150)
    notes = models.TextField('Notes', blank=True, null=True)
    vmfs_root_used = models.CharField('VMFS-root used', blank=True, null=True, max_length=150)
    vmfs_apps_used = models.CharField('VMFS-apps used', blank=True, null=True, max_length=150)
    vmfs_data_used = models.CharField('VMFS-data used', blank=True, null=True, max_length=150)
    processors = models.CharField('Processors', blank=True, null=True, max_length=150)
    memory = models.CharField('Memory', blank=True, null=True, max_length=150)
    last_patch_days_ago = models.CharField('Last Patch in days ago', blank=True, null=True, max_length=150)
    system_check = models.CharField('System Check', blank=True, null=True, max_length=150)
    last_health_check = models.DateTimeField(null=True, blank=True)
    fetch_details = models.BooleanField(default=True)
    last_cron_run = models.DateTimeField(blank=True, null=True)

    def fetch_all_ssh_details(self):
        if not self.fetch_details:
            return {
                "db": "SKIPPED",
                "nginx": "SKIPPED",
                "puppet_controlled": "SKIPPED",
                "httpd": "SKIPPED",
                "vmfs_root_used": "SKIPPED",
                "vmfs_apps_used": "SKIPPED",
                "vmfs_data_used": "SKIPPED",
                "ip_address": "SKIPPED",
                "processors": "SKIPPED",
                "memory": "SKIPPED",
                "last_patch_days_ago": "SKIPPED",
                "system_check": "SKIPPED",
            }

        import re
        import socket
        import paramiko
        from django.conf import settings

        def run_command(ssh_client, command, timeout=15):
            stdin, stdout, stderr = ssh_client.exec_command(command, timeout=timeout)
            output = stdout.read().decode().strip()
            error = stderr.read().decode().strip()
            return (output or error).strip()

        def extract_version(text):
            match = re.search(r"(\d+\.\d+(?:\.\d+)?)", text or "")
            return match.group(1) if match else None

        def parse_vmfs_free(output, device_name):
            if output:
                for line in output.splitlines():
                    if line.startswith("Filesystem"):
                        continue

                    if device_name in line:
                        parts = line.split()
                        if len(parts) >= 5:
                            used_str = parts[4].replace("%", "")
                            if used_str.isdigit():
                                used = int(used_str)
                                return f"{100 - used}%"
            return ""

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            private_key = paramiko.RSAKey.from_private_key_file(
                "/home/lib/lacddt/.ssh/id_rsa",
                password=settings.SSH_PASSPHRASE
            )

            ssh.connect(
                self.hostname,
                port=22,
                username=settings.SSH_USER_NAME,
                pkey=private_key,
                timeout=10,
                banner_timeout=10,
                auth_timeout=10,
            )

            details = {}

            # DB
            postgres_process = run_command(ssh, "ps -ef | grep '[p]ostgres'")
            postgres_service = run_command(
                ssh,
                "systemctl is-active postgresql 2>/dev/null"
            )

            if postgres_process or postgres_service == "active":
                version_output = run_command(ssh, "psql --version 2>/dev/null")
                version = extract_version(version_output)
                details["db"] = f"PostgreSQL {version}" if version else "PostgreSQL"
            else:
                mysql_process = run_command(
                    ssh,
                    "ps -ef | grep '[m]ysqld\\|[m]ariadbd'"
                )
                mysql_service = run_command(
                    ssh,
                    "systemctl is-active mysqld 2>/dev/null || systemctl is-active mariadb 2>/dev/null"
                )

                if mysql_process or mysql_service == "active":
                    version_output = run_command(
                        ssh,
                        "mysql --version 2>/dev/null || mariadbd --version 2>/dev/null"
                    )
                    version = extract_version(version_output)

                    if "mariadb" in version_output.lower():
                        details["db"] = f"MariaDB {version}" if version else "MariaDB"
                    else:
                        details["db"] = f"MySQL {version}" if version else "MySQL"
                else:
                    details["db"] = "No-DB"

            # OS / nginx field - same behaviour as your live ssh_nginx
            os_output = run_command(
                ssh,
                "cat /etc/rocky-release 2>/dev/null || cat /etc/redhat-release 2>/dev/null"
            )

            if os_output:
                os_release = os_output.splitlines()[0]

                if "(" in os_release:
                    os_release = os_release.split("(")[0].strip()

                parts = os_release.split()
                if "release" in parts:
                    parts.remove("release")

                details["nginx"] = " ".join(parts)
            else:
                details["nginx"] = "-----"

            # Puppet
            puppet_output = run_command(
                ssh,
                "rpm -q --qf '%{VERSION}-%{RELEASE}\\n' puppet-agent 2>/dev/null"
            )

            if puppet_output and "not installed" not in puppet_output.lower():
                details["puppet_controlled"] = f"Puppet {puppet_output.split('-')[0]}"
            else:
                details["puppet_controlled"] = "-----"

            # HTTPD
            httpd_output = run_command(ssh, "httpd -v 2>/dev/null")

            if httpd_output:
                apache_version = None
                build_date = None

                for line in httpd_output.splitlines():
                    if "Server version:" in line:
                        apache_version = line.split("Server version:")[1].strip().split()[0]

                    if "Server built:" in line:
                        parts = line.split("Server built:")[1].strip().split()
                        if len(parts) >= 3:
                            month = parts[0]
                            year = parts[2]
                            build_date = f"{year}/{month}"

                if apache_version and build_date:
                    details["httpd"] = f"{apache_version}\nbuilt: {build_date}"
                elif apache_version:
                    details["httpd"] = apache_version
                else:
                    details["httpd"] = "-----"
            else:
                details["httpd"] = "-----"

            # VMFS
            root_output = run_command(ssh, "df -h /dev/mapper/VMFS-root 2>/dev/null")
            apps_output = run_command(ssh, "df -h /dev/mapper/VMFS-apps 2>/dev/null")
            data_output = run_command(ssh, "df -h /dev/mapper/VMFS-data 2>/dev/null")

            details["vmfs_root_used"] = parse_vmfs_free(root_output, "/dev/mapper/VMFS-root")
            details["vmfs_apps_used"] = parse_vmfs_free(apps_output, "/dev/mapper/VMFS-apps")
            details["vmfs_data_used"] = parse_vmfs_free(data_output, "/dev/mapper/VMFS-data")

            # IP address - closer to your old nslookup behaviour
            try:
                details["ip_address"] = socket.gethostbyname(self.hostname)
            except Exception:
                ip_output = run_command(
                    ssh,
                    "hostname -I 2>/dev/null | awk '{print $1}'"
                )
                details["ip_address"] = ip_output or "-----"

            # Processors
            processors_output = run_command(
                ssh,
                "grep -c ^processor /proc/cpuinfo 2>/dev/null"
            )
            details["processors"] = int(processors_output) if processors_output.isdigit() else "-----"

            # Memory
            mem_output = run_command(
                ssh,
                "cat /proc/meminfo | grep MemTotal"
            )

            if mem_output:
                parts = mem_output.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    mem_kb = int(parts[1])
                    mem_gb = mem_kb / (1024 ** 2)
                    details["memory"] = round(mem_gb, 2)
                else:
                    details["memory"] = "Unknown"
            else:
                details["memory"] = "-----"

            # Last patch days ago / uptime days
            patch_cmd = 'boot=$(uptime -s); echo $(( ( $(date +%s) - $(date -d "$boot" +%s) ) / 86400 ))'
            patch_output = run_command(ssh, patch_cmd)
            details["last_patch_days_ago"] = int(patch_output) if patch_output.isdigit() else "-----"

            # Health check
            health_cmd = (
                'bash -c \''
                'errors=$(journalctl -p err -n 20); '
                'echo "$errors"; '
                'if [ -z "$errors" ]; then echo "HEALTHY"; else echo "ERRORS"; fi'
                '\''
            )

            health_output = run_command(ssh, health_cmd)

            if health_output:
                lines = health_output.splitlines()
                status = lines[-1]
                logs = "\n".join(lines[:-1])

                if status == "HEALTHY":
                    details["system_check"] = "HEALTHY"
                else:
                    details["system_check"] = f"ERRORS\n{logs}"
            else:
                details["system_check"] = "-----"

            return details

        finally:
            ssh.close()
    #new
    @property
    def should_fetch_details(self):
        return self.fetch_details is True
    @property
    def print_hostname(self):
        return self.hostname

    @property
    def ssh_db(self):
        if not self.fetch_details:
            return "SKIPPED"

        import re
        import paramiko
        from django.conf import settings

        def run_command(ssh_client, command):
            stdin, stdout, stderr = ssh_client.exec_command(command)
            output = stdout.read().decode().strip()
            error = stderr.read().decode().strip()
            return (output or error).strip()

        def extract_version(text):
            match = re.search(r"(\d+\.\d+(?:\.\d+)?)", text)
            return match.group(1) if match else None

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            private_key = paramiko.RSAKey.from_private_key_file(
                "/home/lib/lacddt/.ssh/id_rsa",
                password=settings.SSH_PASSPHRASE
            )

            ssh.connect(
                self.hostname,
                port=22,
                username=settings.SSH_USER_NAME,
                pkey=private_key,
                timeout=10
            )

            # -------------------------------------------------
            # 1. Check PostgreSQL (PROCESS OR SERVICE RUNNING)
            # -------------------------------------------------
            postgres_process = run_command(ssh, "ps -ef | grep '[p]ostgres'")
            postgres_service = run_command(ssh, "systemctl is-active postgresql 2>/dev/null")

            if postgres_process or postgres_service == "active":
                version_output = run_command(ssh, "psql --version 2>/dev/null")
                version = extract_version(version_output)
                return f"PostgreSQL {version}" if version else "PostgreSQL"

            # -------------------------------------------------
            # 2. Check MySQL / MariaDB (PROCESS OR SERVICE RUNNING)
            # -------------------------------------------------
            mysql_process = run_command(ssh, "ps -ef | grep '[m]ysqld\\|[m]ariadbd'")
            mysql_service = run_command(ssh,
                                        "systemctl is-active mysqld 2>/dev/null || systemctl is-active mariadb 2>/dev/null")

            if mysql_process or mysql_service == "active":

                version_output = run_command(
                    ssh,
                    "mysql --version 2>/dev/null || mariadbd --version 2>/dev/null"
                )

                version = extract_version(version_output)

                if "mariadb" in version_output.lower():
                    return f"MariaDB {version}" if version else "MariaDB"
                else:
                    return f"MySQL {version}" if version else "No-DB"

            # -------------------------------------------------
            # 3. No database detected
            # -------------------------------------------------
            return "No-DB"

        except Exception:
            return "No-DB"

        finally:
            ssh.close()

    @property
    def ssh_nginx(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            # Get OS and nginx info
            stdin, stdout, stderr = ssh.exec_command("cat /etc/rocky-release; nginx -v")

            output = stdout.read().decode().strip()

            if not output:
                return '-----'

            lines = output.splitlines()
            os_release = lines[0]

            # Remove parentheses content, e.g. (Green Obsidian)
            if "(" in os_release:
                os_release = os_release.split("(")[0].strip()

            # Remove the word "release" to get format "Rocky Linux 8.10"
            # Usually, the output is like: "Rocky Linux release 8.10"
            parts = os_release.split()
            if "release" in parts:
                release_index = parts.index("release")
                # Remove "release"
                parts.pop(release_index)
                os_release = " ".join(parts)

            return os_release

        except paramiko.AuthenticationException:
            return '-----'

        except paramiko.SSHException as sshException:
            return f'-----'

        except Exception as e:
            return f'-----'

        finally:
            ssh.close()

    @property
    def ssh_puppet_controlled(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22  # Default SSH port
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        # Load private key with passphrase
        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            # Connect
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            # Query only puppet-agent version
            command = "rpm -q --qf '%{VERSION}-%{RELEASE}\n' puppet-agent"
            stdin, stdout, stderr = ssh.exec_command(command)

            version = stdout.read().decode().strip()

            if not version:
                return '-----'

            # Extract only the version part before the first dash
            clean_version = version.split('-')[0]

            return f'Puppet {clean_version}'

        except paramiko.AuthenticationException:
            return '-----'

        except paramiko.SSHException as sshException:
            return f'-----'

        except Exception as e:
            return f'-----'

        finally:
            ssh.close()

    @property
    def ssh_httpd(self):
        if not self.fetch_details:
            return "SKIPPED"
        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            stdin, stdout, stderr = ssh.exec_command("httpd -v")
            output = stdout.read().decode().strip()

            if not output:
                return '-----'

            # Example output:
            # Server version: Apache/2.4.37 (Rocky Linux)
            # Server built:   Sep 8 2025 14:18:35

            lines = output.splitlines()

            apache_version = None
            build_date = None

            for line in lines:
                if "Server version:" in line:
                    # Extract Apache/2.4.37
                    apache_version = line.split("Server version:")[1].strip().split()[0]

                if "Server built:" in line:
                    # Extract "Sep 8 2025"
                    parts = line.split("Server built:")[1].strip().split()
                    if len(parts) >= 3:
                        month = parts[0]
                        year = parts[2]
                        build_date = f"{year}/{month}"

            if not apache_version:
                return '-----'

            if build_date:
                return f"{apache_version}\nbuilt: {build_date}"

            return apache_version

        except paramiko.AuthenticationException:
            return '-----'

        except paramiko.SSHException as sshException:
            return f'-----'

        except Exception as e:
            return f'-----'

        finally:
            ssh.close()

    @property
    def ssh_vmfs_root_used(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            stdin, stdout, stderr = ssh.exec_command('df -h /dev/mapper/VMFS-root')
            output = stdout.read().decode()

            if output:
                for line in output.splitlines():
                    if line.startswith("Filesystem"):
                        continue

                    if "/dev/mapper/VMFS-root" in line:
                        parts = line.split()
                        if len(parts) >= 5:
                            used_str = parts[4]  # example "73%"
                            # remove "%" and convert
                            used = int(used_str.replace("%", ""))
                            free = 100 - used
                            return f"{free}%"

            return ""

        except paramiko.AuthenticationException:
            return ''

        except paramiko.SSHException as sshException:
            return f''

        except Exception as e:
            return f''

        finally:
            ssh.close()

    @property
    def ssh_vmfs_apps_used(self):
        if not self.fetch_details:
            return "SKIPPED"
        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            stdin, stdout, stderr = ssh.exec_command('df -h /dev/mapper/VMFS-apps')
            output = stdout.read().decode()

            if output:
                for line in output.splitlines():
                    if line.startswith("Filesystem"):
                        continue

                    if "/dev/mapper/VMFS-apps" in line:
                        parts = line.split()
                        if len(parts) >= 5:
                            used_str = parts[4]  # e.g. "67%"
                            used = int(used_str.replace("%", ""))
                            free = 100 - used
                            return f"{free}%"

            return ""

        except paramiko.AuthenticationException:
            return ''

        except paramiko.SSHException as sshException:
            return f''

        except Exception as e:
            return f''

        finally:
            ssh.close()

    @property
    def ssh_vmfs_data_used(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            stdin, stdout, stderr = ssh.exec_command('df -h /dev/mapper/VMFS-data')
            output = stdout.read().decode()

            if output:
                for line in output.splitlines():
                    if line.startswith("Filesystem"):
                        continue

                    if "/dev/mapper/VMFS-data" in line:
                        parts = line.split()
                        if len(parts) >= 5:
                            used_str = parts[4]  # e.g. "79%"
                            used = int(used_str.replace("%", ""))
                            free = 100 - used
                            return f"{free}%"

            return ""

        except paramiko.AuthenticationException:
            return ''

        except paramiko.SSHException as sshException:
            return f''

        except Exception as e:
            return f''

        finally:
            ssh.close()

    @property
    def ssh_ip_address(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22  # Default SSH port
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"  # e.g., "/home/user/.ssh/id_rsa"
        passphrase = ssh_passphrase

        # Initialize the SSH client
        ssh = paramiko.SSHClient()

        # Add the remote server's SSH key automatically to known hosts
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        # Load the private key
        # private_key = paramiko.RSAKey.from_private_key_file(private_key_path)
        private_key = paramiko.RSAKey.from_private_key_file(private_key_path, password=passphrase)

        try:
            # Connect to the remote server using the private key
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            # Run the nslookup command
            result = subprocess.run(['nslookup', hostname], capture_output=True, text=True, check=True)

            # Print the output
            output = result.stdout

            # Extract the relevant lines
            lines = output.splitlines()
            address_count = 0  # Initialize counter for addresses
            second_address = None  # Variable to store the second address

            for line in lines:
                # Look for lines containing 'Address'
                if 'Address' in line:
                    address_count += 1
                    if address_count == 2:  # Check if it's the second address
                        second_address = line.split()[-1]
                        print(second_address)
                        break  # Exit loop after finding the second address

            if second_address:
                return (f"{second_address}")
            else:
                return ("Second address not found.")

        except paramiko.AuthenticationException:
            print("-----")

        except paramiko.SSHException as sshException:
            print(f"-----")

        except Exception as e:
            print(f"-----")

    @property
    def ssh_processors(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            # Command to count processors (CPU cores / threads)
            stdin, stdout, stderr = ssh.exec_command('grep -c ^processor /proc/cpuinfo')
            output = stdout.read().decode().strip()

            if output.isdigit():
                return int(output)

            return "-----"

        except paramiko.AuthenticationException:
            return '-----'

        except paramiko.SSHException as sshException:
            return f'-----'

        except Exception as e:
            return f'-----'

        finally:
            ssh.close()

    @property
    def ssh_mem_total_gb(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            stdin, stdout, stderr = ssh.exec_command('cat /proc/meminfo | grep MemTotal')
            output = stdout.read().decode().strip()

            if output:
                parts = output.split()
                if len(parts) >= 2:
                    try:
                        mem_kb = int(parts[1])
                        mem_gb = mem_kb / (1024 ** 2)  # convert kB to GB
                        return round(mem_gb, 2)
                    except ValueError:
                        return "Unknown"

            return "-----"

        except paramiko.AuthenticationException:
            return '------'

        except paramiko.SSHException as sshException:
            return f'------'

        except Exception as e:
            return f'-----'

        finally:
            ssh.close()

    @property
    def ssh_last_patch_days_ago(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            cmd = 'boot=$(uptime -s); echo $(( ( $(date +%s) - $(date -d "$boot" +%s) ) / 86400 ))'
            stdin, stdout, stderr = ssh.exec_command(cmd)
            output = stdout.read().decode().strip()

            if output.isdigit():
                return int(output)
            else:
                return "-----"

        except paramiko.AuthenticationException:
            return '-----'

        except paramiko.SSHException as sshException:
            return f'-----'

        except Exception as e:
            return f'-----'

        finally:
            ssh.close()

    @property
    def ssh_healthy_check(self):
        if not self.fetch_details:
            return "SKIPPED"

        ssh_user_name = settings.SSH_USER_NAME
        ssh_passphrase = settings.SSH_PASSPHRASE

        hostname = self.hostname
        port = 22
        username = ssh_user_name
        private_key_path = "/home/lib/lacddt/.ssh/id_rsa"
        passphrase = ssh_passphrase

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        private_key = paramiko.RSAKey.from_private_key_file(
            private_key_path,
            password=passphrase
        )

        # Command MUST be run via bash
        command = (
            'bash -c \''
            'errors=$(journalctl -p err -n 20); '
            'echo "$errors"; '
            'if [ -z "$errors" ]; then echo "HEALTHY"; else echo "ERRORS"; fi'
            '\''
        )

        try:
            ssh.connect(hostname, port=port, username=username, pkey=private_key)

            stdin, stdout, stderr = ssh.exec_command(command)
            output = stdout.read().decode().strip()

            if not output:
                return '-----'

            lines = output.splitlines()

            status = lines[-1]  # HEALTHY or ERRORS
            logs = "\n".join(lines[:-1])

            if status == "HEALTHY":
                return "HEALTHY"

            return f"ERRORS\n{logs}"

        except paramiko.AuthenticationException:
            return '-----'

        except paramiko.SSHException:
            return '-----'

        except Exception:
            return '-----'

        finally:
            ssh.close()

    @property
    def days_since_last_health_check(self):
        if not self.fetch_details:
            return "SKIPPED"

        if not self.last_health_check:
            return "Never checked"

        delta = now() - self.last_health_check
        seconds = delta.total_seconds()

        if seconds < 60:
            return "Just now"
        elif seconds < 3600:
            minutes = int(seconds // 60)
            return f"{minutes} min ago"
        elif seconds < 86400:
            hours = int(seconds // 3600)
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        else:
            days = delta.days
            return f"{days} day{'s' if days > 1 else ''} ago"

class Testing_Status_r(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name

class Statement_Status_r(models.Model):
    name = models.CharField(max_length=150)
    def __str__(self):
        return self.name


class Tasked_to(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField(max_length=254, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["name"]




class AccessStatement(models.Model):
    url = models.CharField('URL', blank=True, null=True, max_length=150)
    word21 = models.CharField('WORD21', blank=True, null=True, max_length=150)
    jira_nr = models.CharField('Jira No', blank=True, null=True, max_length=100)
    wa_statement_tasked_to = models.CharField('WA Statement tasked to', blank=True, null=True, max_length=100)
    wa_statement_tasked_to_last = models.ForeignKey(
        Tasked_to,
        on_delete=models.SET_NULL,
        blank=True,
        null=True
    )
    assigned_at = models.DateTimeField(null=True, blank=True)
    site = models.CharField('Site', blank=True, null=True, max_length=150)
    owning_team = models.CharField('Owning Team', blank=True, null=True, max_length=150)
    content_service_manager = models.CharField('Content Service Manager', blank=True, null=True, max_length=150)
    tech_contact = models.CharField('Tech Contact', blank=True, null=True, max_length=150)
    architecture = models.CharField('Tech Contact', blank=True, null=True, max_length=150)
    physical_location_server = models.CharField('Physical Location Server', blank=True, null=True, max_length=200)
    physical_location_directory_file = models.CharField('Physical Location Directory-File', blank=True, null=True, max_length=200)
    how_deploy = models.TextField('How to deploy', blank=True, null=True)
    testing_status = models.CharField('Testing Status', blank=True, null=True, max_length=100)
    testing_status_r = models.ForeignKey(Testing_Status_r, on_delete=models.CASCADE, blank=True, null=True, max_length=30)
    access_statement_status = models.CharField('Accessibility Statement Status', blank=True, null=True, max_length=100)
    access_statement_status_r = models.ForeignKey(Statement_Status_r, on_delete=models.CASCADE, blank=True, null=True, max_length=30)
    testing_date = models.DateField(blank=True, default=None, null=True)
    expiry_date = models.DateField(blank=True, default=None, null=True)
    statement_status_date = models.DateField(blank=True, default=None, null=True)
    issues_target_date = models.DateField(blank=True, default=None, null=True)
    re_test_date = models.DateField(blank=True, default=None, null=True)
    notes = models.TextField('Notes', blank=True, null=True)
    def save(self, *args, **kwargs):
        # Track the current assignment, not the age of the staff record.
        update_fields = kwargs.get("update_fields")
        assignment_fields = {"wa_statement_tasked_to_last", "wa_statement_tasked_to_last_id"}
        if update_fields is None or assignment_fields.intersection(update_fields):
            from django.db import router
            database = kwargs.get("using") or router.db_for_write(type(self), instance=self)
            previous = None
            if self.pk is not None:
                previous = type(self).objects.using(database).filter(pk=self.pk).values(
                    "wa_statement_tasked_to_last_id", "assigned_at"
                ).first()
            if self.wa_statement_tasked_to_last_id is None:
                self.assigned_at = None
            elif previous is None or previous["wa_statement_tasked_to_last_id"] != self.wa_statement_tasked_to_last_id:
                self.assigned_at = now()
            else:
                self.assigned_at = previous["assigned_at"]
            if update_fields is not None:
                kwargs["update_fields"] = set(update_fields) | {"assigned_at"}
        super().save(*args, **kwargs)

    @property
    def assignment_duration_days(self):
        if not self.wa_statement_tasked_to_last_id or not self.assigned_at:
            return None
        return max(0, (now() - self.assigned_at).days)

    def __str__(self):
        return self.url


class GoogleAnalyticsStats(models.Model):
    property_id = models.CharField(max_length=32, unique=True)
    property_name = models.CharField(max_length=255)

    date = models.DateField()
    last_synced_at = models.DateTimeField(null=True, blank=True)

    daily_users = models.PositiveIntegerField(default=0)
    monthly_users = models.PositiveIntegerField(default=0)

    earliest_data_date = models.DateField(null=True, blank=True)

    monthly_users_data = models.JSONField(default=dict, blank=True)
    monthly_sessions_data = models.JSONField(default=dict, blank=True)
    monthly_views_data = models.JSONField(default=dict, blank=True)

    ga4_measurement_ids = models.JSONField(

        default=list,

        blank=True,

        help_text="GA4 Measurement IDs belonging to this property",

    )

    created_at = models.DateTimeField(auto_now_add=True)



