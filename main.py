import os
import sys
from tkinter.filedialog import askopenfile, askopenfilename,askopenfilenames
from tkinter.messagebox import askyesno, showinfo, showwarning, showerror
import threading
import tkinter as tk
from datetime import datetime
import paramiko
import time
import json
from tkinter import ttk
from paramiko.channel import Channel

class ServiceMatrixComplex:
    def __init__(self, parameters : list):
        self.ComplexSettings = parameters
        self.ServerNotebook = ttk.Notebook(master=window)
        self.ServerNotebook.pack()
        self.ServersList = []

        for index,params in enumerate(self.ComplexSettings):
            new_tab = ServerFrame(self,index,params['Name'],params['Address'],params['UserSSH'],'',params['BackupTimer'])
            self.ServersList.append(new_tab)
            self.ServerNotebook.add(new_tab.LabelFrame,text=params['Name'], image=new_tab.GrayStatus, compound='left')

    def create_rect_image(self,new_color="green", size_x=8,size_y=8):
        image = tk.PhotoImage(width=size_x, height=size_y)
        for x in range(size_x):
            for y in range(size_y):
                image.put(new_color, (x, y))
        return image

class ServerFrame:
    def __init__(self, parent, current_tab, tab_name, addr_server, user_ssh, pass_ssh, bkp_timer):
        self.Parent = parent
        self.NotebookTab = current_tab
        self.NotebookName = tab_name
        self.ServerLogPrefix = current_tab
        self.AddrServer = addr_server
        self.UserSSH = user_ssh
        self.PassSSH = pass_ssh
        self.ButtonWidth = 16
        self.ButtonPadX = 2
        self.ButtonPadY = 1
        self.ButtonsControlList = []
        self.ServiceStatus = False
        self.BackupTimer = bkp_timer

        self.ThreadServerChecker = None
        self.BackgroundCheckerRunning = False
        self.BackgroundWorkerEvent = threading.Event()

        self.ThreadAutoBackup = None
        self.AutoBackupRunning = False
        self.AutoBackupEvent = threading.Event()

        self.GreenStatus = self.Parent.create_rect_image('green',10,10)
        self.OrangeStatus = self.Parent.create_rect_image('orange', 10,10)
        self.RedStatus = self.Parent.create_rect_image('red', 10,10)
        self.GrayStatus = self.Parent.create_rect_image('gray', 10, 10)

        self.SessionSSHServer = SSH(self.ServerLogPrefix, self, self.AddrServer, 22, False, '', 22, '', '',
                                    self.UserSSH, self.PassSSH)
        self.SessionSSHStatus = SSH(self.ServerLogPrefix, self, self.AddrServer, 22, False, '', 22, '', '',
                                    self.UserSSH, self.PassSSH)
        self.LabelFrame = tk.LabelFrame(master=parent.ServerNotebook, text=f'Сервис матрицы {self.NotebookName}',labelanchor='n')
        self.ConnectFrame = tk.LabelFrame(master=self.LabelFrame, text=f'Подключение')
        self.UserNameLabel = tk.Label(master=self.ConnectFrame, text="Пользователь: ", anchor='e',width=14)
        self.UserNameEntry = tk.Entry(master=self.ConnectFrame, state="normal")
        self.UserNameEntry.delete(0, tk.END)
        self.UserNameEntry.insert(0, self.UserSSH)
        self.PasswordLabel = tk.Label(master=self.ConnectFrame, text="Пароль: ", anchor='e')
        self.PasswordEntry = tk.Entry(master=self.ConnectFrame, state="normal", show='*')
        self.PasswordEntry.delete(0, tk.END)
        self.PasswordEntry.insert(0, self.PassSSH)
        self.IpAddressLabel = tk.Label(master=self.ConnectFrame, text="IP адрес: ", anchor='e',width=14)
        self.IpAddressEntry = tk.Entry(master=self.ConnectFrame, state="normal")
        self.IpAddressEntry.delete(0, tk.END)
        self.IpAddressEntry.insert(0, self.AddrServer)
        self.ConnectButton = tk.Button(master=self.ConnectFrame, text='Подключиться', width=self.ButtonWidth, command=lambda : self.server_command('connect'))
        self.ServiceFrame = tk.LabelFrame(master=self.LabelFrame, text=f'Управление службой')
        self.RestartButton = tk.Button(master=self.ServiceFrame, text='Запустить', width=self.ButtonWidth, command=lambda : self.server_command('restart_server'))
        self.ButtonsControlList.append(self.RestartButton)
        self.StopButton = tk.Button(master=self.ServiceFrame, text='Остановить', width=self.ButtonWidth, command=lambda : self.server_command('stop_server'))
        self.ButtonsControlList.append(self.StopButton)
        self.GetServiceButton = tk.Button(master=self.ServiceFrame, text='Скачать\nконфигурацию', width=self.ButtonWidth, command=lambda : self.server_command('get_server'))
        self.ButtonsControlList.append(self.GetServiceButton)
        self.PutServiceButton = tk.Button(master=self.ServiceFrame, text='Обновить\nконфигурацию', width=self.ButtonWidth, command=self.btn_load_storage_clicked)
        self.ButtonsControlList.append(self.PutServiceButton)
        self.OpenFolderButton = tk.Button(master=self.ServiceFrame, text='Открыть каталог\nконфигураций', width=self.ButtonWidth, command=self.open_current_folder)
        self.ButtonsControlList.append(self.OpenFolderButton)
        self.StateAutoBackup = tk.BooleanVar(master=self.ServiceFrame)
        self.StateAutoBackup.set(False)
        self.ChkAutoBackup = tk.Checkbutton(master=self.ServiceFrame, text="Автобэкап",
                                                  variable=self.StateAutoBackup,command=self.chk_autobackup_clicked)
        self.ButtonsControlList.append(self.ChkAutoBackup)

        #Отрисовка
        self.CurrentRow = 0

        self.LabelFrame.grid(row=0, column=0, columnspan=4, sticky='ew')
        self.ConnectFrame.grid(row=self.CurrentRow, column=0, columnspan=4, sticky='ew')
        self.UserNameLabel.grid(row=0, column=0, sticky='ew')
        self.UserNameEntry.grid(row=0, column=1, sticky='ew')
        self.IpAddressLabel.grid(row=0, column=2, sticky='ew')
        self.IpAddressEntry.grid(row=0, column=3, sticky='ew')
        self.PasswordLabel.grid(row=1, column=0, sticky='ew')
        self.PasswordEntry.grid(row=1, column=1, sticky='ew')
        self.ConnectButton.grid(row=1, column=3, padx=self.ButtonPadX, pady=self.ButtonPadY, sticky='ew')

        self.CurrentRow += 1
        self.ServiceFrame.grid(row=self.CurrentRow, column=0, columnspan=4, sticky='ew')
        self.RestartButton.grid(row=0, column=0, padx=self.ButtonPadX, pady=self.ButtonPadY, sticky='ewns')
        self.StopButton.grid(row=0, column=1, padx=self.ButtonPadX, pady=self.ButtonPadY, sticky='ewns')
        self.GetServiceButton.grid(row=0, column=2, padx=self.ButtonPadX, pady=self.ButtonPadY, sticky='ewns')
        self.PutServiceButton.grid(row=0, column=3, padx=self.ButtonPadX, pady=self.ButtonPadY, sticky='ewns')
        self.OpenFolderButton.grid(row=1, column=2, padx=self.ButtonPadX, pady=self.ButtonPadY, sticky='ewns')
        self.ChkAutoBackup.grid(row=1, column=3, padx=self.ButtonPadX, pady=self.ButtonPadY, sticky='ew')

        self.change_buttons_state('disabled')

    def _background_checker(self):
        while not self.BackgroundWorkerEvent.is_set():
            self.SessionSSHServer.check_connected()
            if self.SessionSSHServer.ConnectedState is not None:
                if self.SessionSSHServer.ConnectedState:
                    self.change_buttons_state('normal')
                    self.widget_connection_state(True)
                    self.ReconnectCount = 0
                    state = self.SessionSSHStatus.check_connected()
                    state = state if state is not None else False
                    if not state:
                        self.SessionSSHStatus.connect()
                        state = self.SessionSSHStatus.check_connected()
                        state = state if state is not None else False
                    if state:
                        try:
                            state = self.SessionSSHStatus.send_command(f'systemctl is-active tonika-matrix-service').strip()
                            self.LabelFrame['text'] = f'Сервис матрицы {self.NotebookName} ({state})'
                            if state == 'active':
                                self.Parent.ServerNotebook.tab(self.NotebookTab, image=self.GreenStatus,compound='left')
                                self.ServiceStatus = True
                            elif state == 'activating' or state == 'deactivating':
                                self.Parent.ServerNotebook.tab(self.NotebookTab, image=self.OrangeStatus,compound='left')
                                self.ServiceStatus = False
                            else:
                                self.Parent.ServerNotebook.tab(self.NotebookTab, image=self.RedStatus, compound='left')
                                self.ServiceStatus = False
                        except Exception as exc:
                            self.Parent.ServerNotebook.tab(self.NotebookTab, image=self.GrayStatus,compound='left')
                            self.LabelFrame['text'] = f'Сервис матрицы {self.NotebookName}'
                            self.ServiceStatus = False
                    else:
                        self.Parent.ServerNotebook.tab(self.NotebookTab, image=self.GrayStatus,compound='left')
                        self.LabelFrame['text'] = f'Сервис матрицы {self.NotebookName}'
                        self.ServiceStatus = False
                else:
                    if self.SessionSSHStatus.check_connected():
                        self.SessionSSHStatus.close()
                    self.Parent.ServerNotebook.tab(self.NotebookTab, image=self.GrayStatus, compound='left')
                    self.ServiceStatus = False
                    self.change_buttons_state('disabled')
                    self.widget_connection_state(False)
                    self.LabelFrame['text'] = f'Сервис матрицы {self.NotebookName}'
                    self.stop_background_worker()
                    break
            time.sleep(3)

    def start_background_worker(self):
        if not self.BackgroundCheckerRunning:
            self.BackgroundCheckerRunning = True
            self.ThreadServerChecker = threading.Thread(target=self._background_checker, daemon=True)
            self.BackgroundWorkerEvent.clear()
            self.ThreadServerChecker.start()

    def stop_background_worker(self):
        if self.BackgroundCheckerRunning:
            self.BackgroundCheckerRunning = False
            if self.ThreadServerChecker is not None:
                self.BackgroundWorkerEvent.set()
                self.ThreadServerChecker.join(timeout=5)

    def _background_autobackup(self):
        while not self.AutoBackupEvent.is_set():
            if self.SessionSSHServer.ConnectedState is not None:
                if self.SessionSSHServer.ConnectedState:
                    self.server_command('get_server')
            time.sleep(self.BackupTimer)

    def start_autobackup(self):
        if not self.AutoBackupRunning:
            self.AutoBackupRunning = True
            self.ThreadAutoBackup = threading.Thread(target=self._background_autobackup, daemon=True)
            self.AutoBackupEvent.clear()
            self.ThreadAutoBackup.start()

    def stop_autobackup(self):
        if self.AutoBackupRunning:
            self.AutoBackupRunning = False
            if self.ThreadAutoBackup is not None:
                self.AutoBackupEvent.set()
                self.ThreadAutoBackup.join(timeout=1)

    def server_command(self,command,**kwargs):
        if command == 'connect':
            threading.Thread(target=self.connect_ssh,daemon=True).start()
        elif command == 'restart_server':
            threading.Thread(target=self.restart_service, daemon=True).start()
        elif command == 'stop_server':
            threading.Thread(target=self.stop_service, daemon=True).start()
        elif command == 'get_server':
            threading.Thread(target=self.get_server, daemon=True).start()
        elif command == 'update_matrix_data':
            threading.Thread(target=self.update_matrix_data, kwargs=kwargs, daemon=True).start()

    def update_matrix_data(self,**kwargs):
        self.change_buttons_state('disabled')
        matrix_data_file = kwargs.get('matrix_data_file', '')
        if self.SessionSSHServer.ConnectedState:
            if matrix_data_file != '':
                service_cat = self.SessionSSHServer.send_command(f'ls /usr/share/tonika/matrix-service', True).splitlines()
                if 'd2_matrix_data' in service_cat:
                    cat = '/usr/share/tonika/matrix-service/d2_matrix_data/'
                    self.SessionSSHServer.connect_sftp()
                    self.SessionSSHServer.send_sftp(matrix_data_file)
                    self.SessionSSHServer.close_sftp()
                    command = f"cd {cat} ; rm -r * ; tar -zxf /home/{self.SessionSSHServer.username}/{os.path.basename(matrix_data_file)}"
                    self.SessionSSHServer.send_command(f'bash -c "{command}"', True)
                    self.SessionSSHServer.send_command(f'rm /home/{self.SessionSSHServer.username}/{os.path.basename(matrix_data_file)}', True)
        self.change_buttons_state('normal')

    def chk_autobackup_clicked(self):
        if self.StateAutoBackup.get():
            self.start_autobackup()
        else:
            threading.Thread(target=self.stop_autobackup, daemon=True).start()


    def btn_load_storage_clicked(self):
        file_path = (str(askopenfilename(filetypes=[("Matrix data archive", "matrix_data*.tar.gz")])))
        file_path = '' if file_path is None else file_path
        if file_path == "()":
            file_path = ""
        if 'matrix_data' in file_path and 'tar.gz' in file_path:
            self.server_command('update_matrix_data',matrix_data_file=file_path)


    def open_current_folder(self):
        if getattr(sys, 'frozen', False):
            path = os.path.dirname(sys.executable)
        else:
            path = os.path.dirname(os.path.abspath(__file__))
        folder = f'{path}/{self.NotebookName}'
        if not os.path.exists(folder):
            os.makedirs(folder, exist_ok=True)
        os.startfile(folder)

    def get_server(self):
        self.change_buttons_state('disabled')
        if self.SessionSSHServer.ConnectedState:
            current_datetime = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            service_filename = f'matrix_data_{current_datetime}.tar.gz'
            synapse_folder = '/usr/share/tonika/matrix-service/'
            if 'd2_matrix_data' in self.SessionSSHServer.send_command(f'ls {synapse_folder}', True) :
                self.update_txt_area(f'Compressing.')
                service_folder = f'/usr/share/tonika/matrix-service/d2_matrix_data'
                command = f"cd {service_folder} ; tar -czvf /home/{self.SessionSSHServer.username}/{service_filename} ./"
                self.SessionSSHServer.send_command(f'bash -c \"{command}\"', True)
                self.SessionSSHServer.connect_sftp()
                dest_dir = f'./{self.NotebookName}/'
                self.SessionSSHServer.receive_sftp(f'/home/{self.SessionSSHServer.username}/{service_filename}',dest_dir)
                self.SessionSSHServer.close_sftp()
                self.SessionSSHServer.send_command(f'rm /home/{self.SessionSSHServer.username}/{service_filename}', True)
        self.change_buttons_state('normal')

    def restart_service(self):
        self.change_buttons_state('disabled')
        if self.SessionSSHServer.ConnectedState:
            self.SessionSSHServer.send_command(f'systemctl unmask tonika-matrix-service',True)
            self.SessionSSHServer.send_command(f'systemctl restart tonika-matrix-service',True)
        self.change_buttons_state('normal')

    def stop_service(self):
        self.change_buttons_state('disabled')
        if self.SessionSSHServer.ConnectedState:
            if askyesno('Остановить сервис матрицы', 'Автоматические и ручные коммутации будут недоступны.\nПродолжить?',icon='warning'):
                self.SessionSSHServer.send_command(f'systemctl stop tonika-matrix-service',True)
        self.change_buttons_state('normal')

    def connect_ssh(self):
        self.SessionSSHServer.host = self.IpAddressEntry.get()
        self.SessionSSHServer.username = self.UserNameEntry.get()
        self.SessionSSHServer.userpass = self.PasswordEntry.get()
        self.SessionSSHStatus.host = self.IpAddressEntry.get()
        self.SessionSSHStatus.username = self.UserNameEntry.get()
        self.SessionSSHStatus.userpass = self.PasswordEntry.get()
        if not self.SessionSSHServer.check_connected():
            self.widget_connection_state(True)
            self.ConnectButton.configure(relief="sunken",text="Подключение...",state='disabled',bg="SystemButtonFace")
            self.SessionSSHServer.connect()
            if self.SessionSSHServer.check_connected():
                self.change_buttons_state('normal')
                self.start_background_worker()
                self.widget_connection_state(True)
            else:
                self.widget_connection_state(False)
        else:
            self.SessionSSHServer.close()
            self.change_buttons_state('disabled')
            if not self.SessionSSHServer.check_connected():
                self.widget_connection_state(False)

    def widget_connection_state(self,new_state):
        if new_state:
            self.ConnectButton.configure(relief="sunken",text="Отключиться",state='normal',bg="#7EC47E")
            self.UserNameEntry['state'] = 'disabled'
            self.PasswordEntry['state'] = 'disabled'
            self.IpAddressEntry['state'] = 'disabled'
        else:
            self.ConnectButton.configure(relief="raised",text="Подключиться",state='normal',bg="SystemButtonFace")
            self.UserNameEntry['state'] = 'normal'
            self.PasswordEntry['state'] = 'normal'
            self.IpAddressEntry['state'] = 'normal'

    def change_buttons_state(self,new_state):
        for btn in self.ButtonsControlList:
            btn['state'] = new_state

    def update_txt_area(self, text='', change_last_line=False):
        ...

class SSH:
    def __init__(self,log_prefix,parent, host,port,jump_flag,jump_host,jump_port,jump_user,jump_pass,user,secret):
        self.LogPrefix = log_prefix
        self.parent = parent
        self.jump_host = paramiko.SSHClient()
        self.jump_host.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.jump_hostTransport = self.jump_host.get_transport()
        self.jump_hostChannel = Channel(1)
        self.jump_host = jump_host
        self.jump_flg = jump_flag
        self.jump_port = jump_port
        self.jump_user = jump_user
        self.jump_pass = jump_pass
        self.sftpTransport = self.client.get_transport()
        self.sftpClient = paramiko.SFTPClient
        self.host = host
        self.port = port
        self.username = user
        self.userpass = secret
        self.load_progress = 0
        self.file_tail = ''
        self.direction = ''
        self.ServerHostname = ''
        self.ConnectedState = False
        self.KeepAlive = 10

    def connect(self, host=None,port=None, jump_flag=None, jump_host=None, jump_port=None, jump_user=None,
                jump_pass=None, user=None, secret=None):
        self.username = user if user is not None else self.username
        self.userpass = secret if user is not None else self.userpass
        self.host = host if host is not None else self.host
        self.port = port if port is not None else self.port
        self.jump_flg = jump_flag if jump_flag is not None else self.jump_flg
        self.jump_host = jump_host if jump_host is not None else self.jump_host
        self.jump_port = jump_port if jump_port is not None else self.jump_port
        self.jump_user = jump_user if jump_user is not None else self.jump_user
        self.jump_pass = jump_pass if jump_pass is not None else self.jump_pass
        self.parent.update_txt_area(f"Starting ssh({self.username})")
        if self.jump_flg:
            self.parent.update_txt_area(f"Connecting via jump host {self.jump_host}")
            self.parent.update_txt_area(f"[Local]--->ssh--->")
            try:
                self.jump_host.connect(hostname=self.jump_host, username=self.jump_user, password=self.jump_pass, port=self.jump_port,
                                       timeout=10)
            except Exception as exc:
                self.parent.update_txt_area(f"Can't connect to Jump host. {exc}")
            else:
                self.parent.update_txt_area(f"{self.jump_host}--->")
                try:
                    self.jump_hostTransport = self.jump_host.get_transport()
                    self.jump_hostChannel = self.jump_hostTransport.open_channel("direct-tcpip", (self.host, self.port),
                                                                                 (self.jump_host, self.port), timeout=10)
                except Exception as exc:
                    self.parent.update_txt_area(f"Can't create channel to host. {exc}")
                else:
                    self.parent.update_txt_area(f"tunnel--->")
                    try:
                        self.client.connect(hostname=self.host, username=self.username, password=self.userpass, sock=self.jump_hostChannel,
                                            timeout=10)
                    except Exception as exc:
                        self.parent.update_txt_area(f"Can't connect via jump host. {exc}")
                    else:
                        self.client.get_transport().set_keepalive(self.KeepAlive)
                        self.parent.update_txt_area(f"ssh--->[device]")

        else:
            try:
                self.client.connect(hostname=self.host, username=self.username, password=self.userpass, timeout=10)
            except Exception as exc:
                self.parent.update_txt_area(f"Can't connect. {exc}")
                self.client.close()
            else:
                self.client.get_transport().set_keepalive(self.KeepAlive)

    def close(self):
        if self.jump_flg:
            self.jump_host.close()
        self.client.close()
        self.ServerHostname = ''
        self.parent.update_txt_area(f"Closed ssh({self.username})")

    def check_connected(self):
        try:
            if self.client is not None:
                transport = self.client.get_transport()
                if transport is not None:
                    output = transport.is_active()
                    self.ConnectedState = output
                else:
                    output = False
                    self.ConnectedState = False
            else:
                output = False
                self.ConnectedState = False
            return output
        except Exception as exc:
            self.ConnectedState = False
            return False

    def send_command(self, command, sudo=False, inputs=None,time_out=None):
        if inputs is None:
            inputs = []
        command = 'sudo -S ' + command if sudo else command
        stdin, stdout, stderr = self.client.exec_command(command,timeout=time_out)
        if sudo:
            stdin.write(self.userpass + '\n')
            stdin.flush()
        for i in inputs:
            stdin.write(i + '\n')
            stdin.flush()
            time.sleep(0.5)
        output = stdout.read().decode('utf-8', errors='ignore')
        errors = stderr.read().decode('utf-8', errors='ignore')
        if self.client.get_transport().is_active():
            if not sudo:
                out_string = output + '\n' + errors
            else:
                out_string = output if output != '' else errors
            return out_string
        else:
            return 'Connection lost' + '\n'

    def connect_sftp(self, host=None,port=None, jump_flag=None, jump_host=None, jump_port=None, jump_user=None,
                jump_pass=None, user=None, secret=None):
        self.username = user if user is not None else self.username
        self.userpass = secret if user is not None else self.userpass
        self.host = host if host is not None else self.host
        self.port = port if port is not None else self.port
        self.jump_flg = jump_flag if jump_flag is not None else self.jump_flg
        self.jump_host = jump_host if jump_host is not None else self.jump_host
        self.jump_port = jump_port if jump_port is not None else self.jump_port
        self.jump_user = jump_user if jump_user is not None else self.jump_user
        self.jump_pass = jump_pass if jump_pass is not None else self.jump_pass
        self.parent.update_txt_area(f"Opening sFTP")
        if self.jump_flg:
            self.parent.update_txt_area(f"Connecting via jump host {self.jump_host}")
            self.parent.update_txt_area(f"[Local]--->ssh--->")
            try:
                self.jump_host.connect(hostname=self.jump_host, username=self.jump_user, password=self.jump_pass, port=self.jump_port,
                                       timeout=10)
            except Exception as exc:
                self.parent.update_txt_area(f"Can't connect to Jump host. {exc}")
            else:
                self.parent.update_txt_area(f"{self.jump_host}--->")
                try:
                    self.jump_hostTransport = self.jump_host.get_transport()
                    self.jump_hostChannel = self.jump_hostTransport.open_channel("direct-tcpip", (self.host, self.port),
                                                                                 (self.jump_host, self.port), timeout=10)
                except Exception as exc:
                    self.parent.update_txt_area(f"Can't create channel to host. {exc}")
                else:
                    self.parent.update_txt_area(f"tunnel--->")
                    try:
                        self.sftpTransport = paramiko.Transport(sock=self.jump_hostChannel)
                        self.sftpTransport.connect(username=self.username, password=self.userpass)
                        self.sftpClient = paramiko.SFTPClient.from_transport(self.sftpTransport)
                    except Exception as exc:
                        self.parent.update_txt_area(f"Can't connect via jump host. {exc}")
                    else:
                        self.parent.update_txt_area(f"sftp--->[device]")
        else:
            self.sftpTransport = paramiko.Transport((self.host, self.port))
            self.sftpTransport.connect(username=self.username, password=self.userpass)
            self.sftpClient = paramiko.SFTPClient.from_transport(self.sftpTransport)

    def send_sftp(self, file_name,dest_dir=None):
        head, tail = os.path.split(file_name)
        self.file_tail = tail
        if dest_dir == None:
            dest_dir = f'/home/{self.username}/'
        try:
            self.load_progress = 0
            self.direction = "Sending"
            self.sftpClient.put(localpath=file_name, remotepath=f'{dest_dir}{tail}', callback=self.status_transmit_sftp)
            self.parent.update_txt_area(f"Sending {tail} file ... 100%",True)
        except Exception as exc:
            self.parent.update_txt_area(f"No send...Problem {exc}")
        else:
            self.parent.update_txt_area(f"File {tail} transmitted OK")
            return 1

    def receive_sftp(self, file_name,dest_dir=None):
        head, tail = os.path.split(file_name)
        self.file_tail = tail
        if dest_dir == None:
            dest_dir = f'./'
        if not os.path.exists(dest_dir):
            os.makedirs(dest_dir)
        try:
            self.load_progress = 0
            self.direction = 'Receiving'
            self.sftpClient.get(remotepath=file_name,localpath=f'{dest_dir}{tail}', callback=self.status_transmit_sftp)
            self.parent.update_txt_area(f"Receiving {tail} file ... 100%", True)
        except Exception as exc:
            self.parent.update_txt_area(f"No receive...Problem {exc}")
        else:
            self.parent.update_txt_area(f"File {tail} received OK")
            return 1

    def status_transmit_sftp(self,current,total):
        proc = current*100//total
        if proc != self.load_progress:
            self.parent.update_txt_area(f"{self.direction} {self.file_tail} file ... {current*100//total}%", True)
            self.load_progress = proc

    def close_sftp(self):
        if self.jump_flg:
            self.jump_host.close()
        self.sftpTransport.close()
        self.parent.update_txt_area(f"Closed sFTP")

def read_settings_json(name):
    try:
        with open(name, 'r', encoding='utf-8') as f:
            params = json.load(f)
    except Exception as exc:
        return
    else:
        return params
    finally:
        f.close()

def write_settings_json():
    global Parameters
    global filename
    try:
        with open(filename, 'w') as f:
            json.dump(Parameters, f, indent=4)
    except Exception as exc:
        pass
    finally:
        f.close()

def destroy_windows(cplx):
    global Parameters
    new_list = []
    for server in cplx.ServersList:
        dict = {}
        dict['Name'] = server.NotebookName
        dict['BackupTimer'] = server.BackupTimer
        dict['Address'] = server.IpAddressEntry.get()
        dict['UserSSH'] = server.UserNameEntry.get()
        new_list.append(dict)
        del dict
    Parameters = new_list
    write_settings_json()
    window.destroy()

window = tk.Tk()
style = ttk.Style()
window.title("Matrix-service control 12.02.2026")
window.resizable(False,False)
default_font = ("Tahoma", 11)
window.option_add('*font',default_font)
style.configure(".", font=default_font)

Parameters = [{'Name':'main','Address':'10.17.70.13','UserSSH':'administrator','BackupTimer':3600},
              {'Name':'backup','Address':'10.17.70.12','UserSSH':'administrator','BackupTimer':3600}
              ]
filename = os.path.join(os.getcwd(), 'MainSettings.json')
if not os.path.exists(filename):
    write_settings_json()
else:
    Parameters = read_settings_json(filename)

Complex = ServiceMatrixComplex(Parameters)

window.protocol("WM_DELETE_WINDOW",lambda: destroy_windows(Complex))

window.mainloop()