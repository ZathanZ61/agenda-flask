import json
from datetime import datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, Frame, Label, Entry, Button

DATA_FILE = Path("data.json").resolve()
BR_DATE_FORMAT = "%d/%m/%Y"
BR_DATETIME_FORMAT = "%d/%m/%Y %H:%M"


# ----------------- ARQUIVO -----------------
def load_data():
    if not DATA_FILE.exists():
        return {"clients": [], "tasks": [], "completed_tasks": []}
    try:
        with DATA_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        clients = data.get("clients", [])
        new_clients = []
        for client in clients:
            if isinstance(client, str):
                new_clients.append({"nome": client, "endereco": "", "telefone": ""})
            elif isinstance(client, dict) and "nome" in client:
                new_clients.append({
                    "nome": client.get("nome", ""),
                    "endereco": client.get("endereco", ""),
                    "telefone": client.get("telefone", "")
                })
        data["clients"] = new_clients

        # Garantir que existe a chave para tarefas concluídas
        if "completed_tasks" not in data:
            data["completed_tasks"] = []

        return data
    except Exception as e:
        messagebox.showerror("Erro", f"Falha ao carregar data.json: {str(e)}")
        return {"clients": [], "tasks": [], "completed_tasks": []}


def save_data(data):
    try:
        with DATA_FILE.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        messagebox.showerror("Erro", f"Falha ao salvar data.json: {str(e)}")


# ----------------- DATA -----------------
def add_months(orig_date, months):
    # Nova implementação mais robusta para adicionar meses
    year = orig_date.year
    month = orig_date.month + months

    # Ajusta ano e mês
    year += (month - 1) // 12
    month = (month - 1) % 12 + 1

    # Encontra o último dia do mês resultante
    if month == 12:
        next_month = 1
        next_year = year + 1
    else:
        next_month = month + 1
        next_year = year

    try:
        last_day = (datetime(next_year, next_month, 1) - timedelta(days=1)).day
        day = min(orig_date.day, last_day)
        return datetime(year, month, day, orig_date.hour, orig_date.minute)
    except ValueError:
        # Se ocorrer algum erro, usa o último dia do mês
        return datetime(year, month, 1, orig_date.hour, orig_date.minute) + timedelta(days=-1)


def compute_next_datetime(dt, recurrence):
    r = recurrence.lower()
    if r == "semanal":
        return dt + timedelta(weeks=1)
    elif r == "mensal":
        return add_months(dt, 1)
    elif r in ["trimestral", "trimedtral"]:
        return add_months(dt, 3)
    elif r == "semestral":
        return add_months(dt, 6)
    elif r == "anual":
        return add_months(dt, 12)
    return None


# ----------------- VALIDAÇÃO DE ENTRADA -----------------
def validate_date_input(action, value_if_allowed):
    if action == '0':  # Deleção é sempre permitida
        return True

    if not value_if_allowed:
        return False

    # Permite apenas dígitos e barras
    if not all(c in '0123456789/' for c in value_if_allowed):
        return False

    # Verifica o formato básico
    parts = value_if_allowed.split('/')
    if len(parts) > 3:
        return False

    for i, part in enumerate(parts):
        if i < 2 and len(part) > 2:
            return False
        if i == 2 and len(part) > 4:
            return False

    return True


def validate_time_input(action, value_if_allowed):
    if action == '0':  # Deleção é sempre permitida
        return True

    if not value_if_allowed:
        return False

    # Permite apenas dígitos e dois-pontos
    if not all(c in '0123456789:' for c in value_if_allowed):
        return False

    # Verifica o formato básico
    parts = value_if_allowed.split(':')
    if len(parts) > 2:
        return False

    for part in parts:
        if len(part) > 2:
            return False

    return True


def format_date_on_focusout(event):
    widget = event.widget
    value = widget.get()

    if not value:
        return

    # Remove qualquer caractere não numérico, exceto barras
    digits = ''.join(c for c in value if c.isdigit())

    if len(digits) >= 1:
        day = digits[:2].zfill(2)
        month = digits[2:4].zfill(2) if len(digits) >= 4 else ''
        year = digits[4:8] if len(digits) >= 8 else ''

        formatted = day
        if month:
            formatted += f'/{month}'
        if year:
            formatted += f'/{year}'

        widget.delete(0, tk.END)
        widget.insert(0, formatted)


def format_time_on_focusout(event):
    widget = event.widget
    value = widget.get()

    if not value:
        return

    # Remove qualquer caractere não numérico, exceto dois-pontos
    digits = ''.join(c for c in value if c.isdigit())

    if len(digits) >= 1:
        hour = digits[:2].zfill(2)
        minute = digits[2:4].zfill(2) if len(digits) >= 4 else '00'

        formatted = f'{hour}:{minute}'

        widget.delete(0, tk.END)
        widget.insert(0, formatted)


def on_phone_change(var):
    current = var.get()
    digits = ''.join(c for c in current if c.isdigit())

    if len(digits) > 11:
        var.set(var.get()[:-1])
        return

    formatted = ""
    if len(digits) >= 1:
        formatted += f"({digits[:2]}"
    if len(digits) >= 3:
        formatted = f"({digits[:2]}) {digits[2:7]}"
    if len(digits) >= 8:
        formatted = f"({digits[:2]}) {digits[2:7]}-{digits[7:11]}"

    if formatted != current:
        var.set(formatted)


# ----------------- APP -----------------
class AgendaApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Agenda de Clientes e Tarefas")
        self.root.geometry("1200x700")
        self.data = load_data()
        self.editing_client_name = None

        self.style = ttk.Style()
        self.style.configure("TFrame", background="#f0f0f0")
        self.style.configure("TLabel", background="#f0f0c0", font=("Arial", 10))
        self.style.configure("Header.TLabel", background="#f0f0c0", font=("Arial", 12, "bold"))
        self.style.configure("TButton", font=("Arial", 10))
        self.style.configure("Treeview", font=("Arial", 10), rowheight=25)
        self.style.configure("Treeview.Heading", font=("Arial", 10, "bold"))
        self.style.configure("OddRow.Treeview", background="#e6e6e6")
        self.style.configure("EvenRow.Treeview", background="#ffffff")

        self.setup_ui()
        self.refresh_client_list()
        self.refresh_table()
        self.refresh_completed_table()

    # ---------- INTERFACE ----------
    def setup_ui(self):
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Aba de Cadastro de Clientes
        self.client_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.client_frame, text="Cadastro de Clientes")

        # Aba de Agendamento de Tarefas
        self.task_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.task_frame, text="Agendamento de Tarefas")

        # Aba de Visualização de Tarefas
        self.view_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.view_frame, text="Visualização de Tarefas")

        # NOVA ABA: Serviços Realizados
        self.completed_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.completed_frame, text="Serviços Realizados")

        self.setup_client_frame()
        self.setup_task_frame()
        self.setup_view_frame()
        self.setup_completed_frame()  # Configurar a nova aba

    def setup_client_frame(self):
        Label(self.client_frame, text="Cadastro de Clientes", font=("Arial", 14, "bold")).grid(row=0, column=0,
                                                                                               columnspan=2, pady=10)
        Label(self.client_frame, text="Nome do Cliente:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.client_name_entry = Entry(self.client_frame, width=30, font=("Arial", 10))
        self.client_name_entry.grid(row=1, column=1, pady=5, padx=5)
        Label(self.client_frame, text="Endereço:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.client_address_entry = Entry(self.client_frame, width=30, font=("Arial", 10))
        self.client_address_entry.grid(row=2, column=1, pady=5, padx=5)
        Label(self.client_frame, text="Telefone ((99) 99999-9999):").grid(row=3, column=0, sticky=tk.W, pady=5)

        self.client_phone_var = tk.StringVar()
        self.client_phone_entry = Entry(self.client_frame, width=30, font=("Arial", 10),
                                        textvariable=self.client_phone_var)
        self.client_phone_entry.grid(row=3, column=1, pady=5, padx=5)
        self.client_phone_var.trace("w", lambda *args: on_phone_change(self.client_phone_var))

        self.add_client_button = Button(self.client_frame, text="Adicionar Cliente", command=self.add_or_save_client,
                                        bg="#4CAF50", fg="white", font=("Arial", 10))
        self.add_client_button.grid(row=4, column=0, columnspan=2, pady=10)
        Label(self.client_frame, text="Clientes Cadastrados:", font=("Arial", 12, "bold")).grid(row=5, column=0,
                                                                                                columnspan=2, pady=10,
                                                                                                sticky=tk.W)
        self.client_tree = ttk.Treeview(self.client_frame, columns=("Nome", "Endereço", "Telefone"), show="headings",
                                        height=10)
        self.client_tree.heading("Nome", text="Nome")
        self.client_tree.heading("Endereço", text="Endereço")
        self.client_tree.heading("Telefone", text="Telefone")
        self.client_tree.column("Nome", width=200)
        self.client_tree.column("Endereço", width=250)
        self.client_tree.column("Telefone", width=150)
        self.client_tree.grid(row=6, column=0, columnspan=2, pady=5)
        edit_remove_frame = Frame(self.client_frame, bg="#f0f0f0")
        edit_remove_frame.grid(row=7, column=0, columnspan=2, pady=10)
        Button(edit_remove_frame, text="Editar Cliente Selecionado", command=self.edit_client, bg="#2196F3", fg="white",
               font=("Arial", 10)).pack(side=tk.LEFT, padx=5)
        Button(edit_remove_frame, text="Remover Cliente Selecionado", command=self.remove_client, bg="#f44336",
               fg="white", font=("Arial", 10)).pack(side=tk.LEFT, padx=5)

    def setup_task_frame(self):
        Label(self.task_frame, text="Agendamento de Tarefas", font=("Arial", 14, "bold")).grid(row=0, column=0,
                                                                                               columnspan=2, pady=10)
        Label(self.task_frame, text="Cliente:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.cliente_combo = ttk.Combobox(self.task_frame, values=[c["nome"] for c in self.data["clients"]], width=27)
        self.cliente_combo.grid(row=1, column=1, pady=5, padx=5)
        Label(self.task_frame, text="Descrição:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.descricao_entry = Entry(self.task_frame, width=30)
        self.descricao_entry.grid(row=2, column=1, pady=5, padx=5)
        Label(self.task_frame, text="Data (DD/MM/AAAA):").grid(row=3, column=0, sticky=tk.W, pady=5)

        # Configuração da entrada de data com validação
        vcmd_date = (self.root.register(validate_date_input), '%d', '%P')
        self.data_entry = Entry(self.task_frame, width=30, validate="key", validatecommand=vcmd_date)
        self.data_entry.grid(row=3, column=1, pady=5, padx=5)
        self.data_entry.insert(0, datetime.now().strftime(BR_DATE_FORMAT))
        self.data_entry.bind('<FocusOut>', format_date_on_focusout)

        Label(self.task_frame, text="Hora (HH:MM):").grid(row=4, column=0, sticky=tk.W, pady=5)

        # Configuração da entrada de hora com validação
        vcmd_time = (self.root.register(validate_time_input), '%d', '%P')
        self.hora_entry = Entry(self.task_frame, width=30, validate="key", validatecommand=vcmd_time)
        self.hora_entry.grid(row=4, column=1, pady=5, padx=5)
        self.hora_entry.insert(0, "09:00")
        self.hora_entry.bind('<FocusOut>', format_time_on_focusout)

        Label(self.task_frame, text="Recorrência:").grid(row=5, column=0, sticky=tk.W, pady=5)
        # Adicionando "Aplicação Única" na lista de recorrências
        self.recorrencia_combo = ttk.Combobox(self.task_frame,
                                              values=["Aplicação Única", "Semanal", "Mensal", "Trimestral", "Semestral",
                                                      "Anual"], width=27)
        self.recorrencia_combo.grid(row=5, column=1, pady=5, padx=5)
        self.recorrencia_combo.set("Aplicação Única")  # Definindo como valor padrão
        Label(self.task_frame, text="Observação:").grid(row=6, column=0, sticky=tk.W, pady=5)
        self.obs_entry = Entry(self.task_frame, width=30)
        self.obs_entry.grid(row=6, column=1, pady=5, padx=5)
        Button(self.task_frame, text="Agendar Tarefa", command=self.add_task, bg="#2196F3", fg="white",
               font=("Arial", 10)).grid(row=7, column=0, columnspan=2, pady=10)

    def setup_view_frame(self):
        Label(self.view_frame, text="Tarefas Agendadas", font=("Arial", 14, "bold")).grid(row=0, column=0, columnspan=5,
                                                                                          pady=10)
        self.tree = ttk.Treeview(self.view_frame, columns=(
        "Cliente", "Endereço", "Descrição", "Data", "Horário", "Status", "Observação"), show="headings", height=15)
        self.tree.heading("Cliente", text="Cliente")
        self.tree.heading("Endereço", text="Endereço")
        self.tree.heading("Descrição", text="Descrição")
        self.tree.heading("Data", text="Data")
        self.tree.heading("Horário", text="Horário")
        self.tree.heading("Status", text="Status")
        self.tree.heading("Observação", text="Observação")
        self.tree.column("Cliente", width=150)
        self.tree.column("Endereço", width=250)
        self.tree.column("Descrição", width=200)
        self.tree.column("Data", width=100)
        self.tree.column("Horário", width=80)
        self.tree.column("Status", width=80)
        self.tree.column("Observação", width=200)
        self.tree.grid(row=1, column=0, columnspan=5, pady=5)
        scrollbar = ttk.Scrollbar(self.view_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.grid(row=1, column=5, sticky=tk.NS, pady=5)
        Button(self.view_frame, text="Marcar como Concluída", command=self.mark_done, bg="#4CAF50", fg="white",
               font=("Arial", 10)).grid(row=2, column=0, pady=10, padx=5)
        Button(self.view_frame, text="Excluir Tarefa", command=self.delete_task, bg="#f44336", fg="white",
               font=("Arial", 10)).grid(row=2, column=1, pady=10, padx=5)
        Button(self.view_frame, text="Atualizar Lista", command=self.refresh_table, bg="#2196F3", fg="white",
               font=("Arial", 10)).grid(row=2, column=2, pady=10, padx=5)

    def setup_completed_frame(self):
        """Nova aba para serviços realizados"""
        Label(self.completed_frame, text="Serviços Realizados", font=("Arial", 14, "bold")).grid(row=0, column=0,
                                                                                                 columnspan=5, pady=10)

        self.completed_tree = ttk.Treeview(self.completed_frame, columns=(
        "Cliente", "Endereço", "Descrição", "Data", "Horário", "Recorrência", "Observação"), show="headings", height=15)
        self.completed_tree.heading("Cliente", text="Cliente")
        self.completed_tree.heading("Endereço", text="Endereço")
        self.completed_tree.heading("Descrição", text="Descrição")
        self.completed_tree.heading("Data", text="Data")
        self.completed_tree.heading("Horário", text="Horário")
        self.completed_tree.heading("Recorrência", text="Recorrência")
        self.completed_tree.heading("Observação", text="Observação")
        self.completed_tree.column("Cliente", width=150)
        self.completed_tree.column("Endereço", width=250)
        self.completed_tree.column("Descrição", width=200)
        self.completed_tree.column("Data", width=100)
        self.completed_tree.column("Horário", width=80)
        self.completed_tree.column("Recorrência", width=100)
        self.completed_tree.column("Observação", width=200)
        self.completed_tree.grid(row=1, column=0, columnspan=5, pady=5)

        scrollbar = ttk.Scrollbar(self.completed_frame, orient=tk.VERTICAL, command=self.completed_tree.yview)
        self.completed_tree.configure(yscroll=scrollbar.set)
        scrollbar.grid(row=1, column=5, sticky=tk.NS, pady=5)

        Button(self.completed_frame, text="Atualizar Lista", command=self.refresh_completed_table, bg="#2196F3",
               fg="white", font=("Arial", 10)).grid(row=2, column=0, pady=10, padx=5)
        Button(self.completed_frame, text="Excluir Serviço", command=self.delete_completed_task, bg="#f44336",
               fg="white", font=("Arial", 10)).grid(row=2, column=1, pady=10, padx=5)

    # ---------- CLIENTES ----------
    def refresh_client_list(self):
        self.data["clients"].sort(key=lambda c: c["nome"].lower())
        for item in self.client_tree.get_children():
            self.client_tree.delete(item)
        for idx, client in enumerate(self.data["clients"]):
            tag = "odd" if idx % 2 else "even"
            self.client_tree.insert("", "end", values=(client["nome"], client["endereco"], client["telefone"]),
                                    tags=(tag,))
        self.client_tree.tag_configure("odd", background="#e6e6e6")
        self.client_tree.tag_configure("even", background="#ffffff")
        if hasattr(self, 'cliente_combo'):
            self.cliente_combo["values"] = [c["nome"] for c in self.data["clients"]]

    def add_or_save_client(self):
        nome = self.client_name_entry.get().strip()
        endereco = self.client_address_entry.get().strip()
        telefone = self.client_phone_entry.get().strip()
        if not nome:
            messagebox.showwarning("Erro", "O nome do cliente não pode be vazio.")
            return
        if self.editing_client_name:
            old_name = self.editing_client_name
            for client in self.data["clients"]:
                if client["nome"] == old_name:
                    client["nome"] = nome
                    client["endereco"] = endereco
                    client["telefone"] = telefone
                    break
            for task in self.data["tasks"]:
                if task["cliente"] == old_name:
                    task["cliente"] = nome
            for task in self.data["completed_tasks"]:
                if task["cliente"] == old_name:
                    task["cliente"] = nome
            self.editing_client_name = None
            messagebox.showinfo("Sucesso", f"Cliente '{nome}' atualizado com sucesso.")
        else:
            if any(c["nome"] == nome for c in self.data["clients"]):
                messagebox.showwarning("Erro", "Cliente já cadastrado.")
                return
            self.data["clients"].append({"nome": nome, "endereco": endereco, "telefone": telefone})
            messagebox.showinfo("Sucesso", f"Cliente '{nome}' adicionado com sucesso.")
        save_data(self.data)
        self.client_name_entry.delete(0, tk.END)
        self.client_address_entry.delete(0, tk.END)
        self.client_phone_var.set("")
        self.add_client_button.config(text="Adicionar Cliente")
        self.refresh_client_list()
        self.refresh_table()

    def edit_client(self):
        selected = self.client_tree.selection()
        if not selected:
            messagebox.showwarning("Erro", "Selecione um cliente para editar.")
            return
        item = self.client_tree.item(selected[0])
        nome, endereco, telefone = item["values"]
        self.client_name_entry.delete(0, tk.END)
        self.client_name_entry.insert(0, nome)
        self.client_address_entry.delete(0, tk.END)
        self.client_address_entry.insert(0, endereco)
        self.client_phone_var.set(telefone)
        self.editing_client_name = nome
        self.add_client_button.config(text="Salvar Alterações")
        messagebox.showinfo("Editar", f"Editando cliente: {nome}. Faça as alterações e clique em 'Salvar Alterações'.")

    def remove_client(self):
        selected = self.client_tree.selection()
        if not selected:
            messagebox.showwarning("Erro", "Selecione um cliente para remover.")
            return
        client_name = self.client_tree.item(selected[0])["values"][0]
        client_tasks = [t for t in self.data["tasks"] if t["cliente"] == client_name]
        client_completed_tasks = [t for t in self.data["completed_tasks"] if t["cliente"] == client_name]

        if client_tasks or client_completed_tasks:
            messagebox.showwarning("Erro",
                                   f"Não é possível remover o cliente '{client_name}' porque existem tarefas associadas.")
            return

        self.data["clients"] = [c for c in self.data["clients"] if c["nome"] != client_name]
        save_data(self.data)
        self.refresh_client_list()
        messagebox.showinfo("Sucesso", f"Cliente '{client_name}' removido com sucesso.")

    # ---------- TAREFAS ----------
    def add_task(self):
        cliente = self.cliente_combo.get().strip()
        if not cliente or cliente not in [c["nome"] for c in self.data["clients"]]:
            messagebox.showwarning("Erro", "Selecione um cliente válido.")
            return
        descricao = self.descricao_entry.get().strip()
        if not descricao:
            messagebox.showwarning("Erro", "A descrição não pode ser vazia.")
            return
        data_str = self.data_entry.get().strip()
        hora_str = self.hora_entry.get().strip()
        try:
            data_hora = datetime.strptime(f"{data_str} {hora_str}", BR_DATETIME_FORMAT)
            if data_hora.date() < datetime.now().date():
                messagebox.showwarning("Erro", "A data deve ser hoje ou no futuro.")
                return
        except ValueError:
            messagebox.showwarning("Erro", "Data ou hora inválida. Use DD/MM/AAAA para data e HH:MM para hora.")
            return
        recorrencia = self.recorrencia_combo.get().strip()
        observacao = self.obs_entry.get().strip()
        self.data["tasks"].append({
            "cliente": cliente,
            "descricao": descricao,
            "data_hora": data_hora.strftime(BR_DATETIME_FORMAT),
            "recorrencia": recorrencia,
            "observacao": observacao,
            "status": "Pendente"
        })
        save_data(self.data)
        self.descricao_entry.delete(0, tk.END)
        self.obs_entry.delete(0, tk.END)
        self.recorrencia_combo.set("Aplicação Única")
        messagebox.showinfo("Sucesso", "Tarefa agendada com sucesso.")
        self.refresh_table()

    def refresh_table(self):
        # Função para obter a data de referência para ordenação
        def get_sort_key(task):
            try:
                return datetime.strptime(task["data_hora"], BR_DATETIME_FORMAT)
            except (ValueError, KeyError):
                return datetime.max

        # Ordena as tarefas pela data de referência
        self.data["tasks"].sort(key=get_sort_key)

        for item in self.tree.get_children():
            self.tree.delete(item)

        for idx, task in enumerate(self.data["tasks"]):
            cliente = task["cliente"]
            client_info = next((c for c in self.data["clients"] if c["nome"] == cliente),
                               {"endereco": "Endereço não encontrado"})
            endereco = client_info.get("endereco", "Endereço não encontrado")
            descricao = task.get("descricao", "")
            data_hora = task.get("data_hora", "")
            observacao = task.get("observacao", "")
            status = task.get("status", "Pendente")

            data = ""
            horario = ""
            try:
                dt = datetime.strptime(data_hora, BR_DATETIME_FORMAT)
                data = dt.strftime(BR_DATE_FORMAT)
                horario = dt.strftime("%H:%M")
            except Exception:
                pass

            tag = "odd" if idx % 2 else "even"
            self.tree.insert("", "end", values=(cliente, endereco, descricao, data, horario, status, observacao),
                             tags=(tag,))

        self.tree.tag_configure("odd", background="#e6e6e6")
        self.tree.tag_configure("even", background="#ffffff")

    def refresh_completed_table(self):
        """Atualiza a tabela de serviços realizados"""

        # Função para obter a data de referência para ordenação (mais recentes primeiro)
        def get_sort_key(task):
            try:
                # Ordena por data, mais recentes primeiro
                return -datetime.strptime(task["data_conclusao"], BR_DATETIME_FORMAT).timestamp()
            except (ValueError, KeyError):
                return 0

        # Ordena as tarefas concluídas pela data de conclusão
        self.data["completed_tasks"].sort(key=get_sort_key)

        for item in self.completed_tree.get_children():
            self.completed_tree.delete(item)

        for idx, task in enumerate(self.data["completed_tasks"]):
            cliente = task["cliente"]
            client_info = next((c for c in self.data["clients"] if c["nome"] == cliente),
                               {"endereco": "Endereço não encontrado"})
            endereco = client_info.get("endereco", "Endereço não encontrado")
            descricao = task.get("descricao", "")
            data_hora = task.get("data_hora", "")
            recorrencia = task.get("recorrencia", "")
            observacao = task.get("observacao", "")

            data = ""
            horario = ""
            try:
                dt = datetime.strptime(data_hora, BR_DATETIME_FORMAT)
                data = dt.strftime(BR_DATE_FORMAT)
                horario = dt.strftime("%H:%M")
            except Exception:
                pass

            tag = "odd" if idx % 2 else "even"
            self.completed_tree.insert("", "end",
                                       values=(cliente, endereco, descricao, data, horario, recorrencia, observacao),
                                       tags=(tag,))

        self.completed_tree.tag_configure("odd", background="#e6e6e6")
        self.completed_tree.tag_configure("even", background="#ffffff")

    def mark_done(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Erro", "Selecione uma tarefa para marcar como concluída.")
            return

        item = self.tree.item(selected[0])
        cliente, _, descricao, data, horario, status, _ = item["values"]

        if status == "Concluída":
            messagebox.showwarning("Erro", "Esta tarefa já foi concluída.")
            return

        # Encontra a tarefa para marcar como concluída
        for i, task in enumerate(self.data["tasks"]):
            if (task["cliente"] == cliente and
                    task["descricao"] == descricao and
                    task.get("data_hora", "").startswith(data)):

                # Adiciona data de conclusão
                task["data_conclusao"] = datetime.now().strftime(BR_DATETIME_FORMAT)

                # Move a tarefa para a lista de concluídas
                completed_task = self.data["tasks"].pop(i)
                self.data["completed_tasks"].append(completed_task)

                # Se for recorrente e não for "Aplicação Única", cria nova tarefa
                if task.get("recorrencia") and task.get("recorrencia") != "Aplicação Única":
                    try:
                        dt = datetime.strptime(task["data_hora"], BR_DATETIME_FORMAT)
                        next_dt = compute_next_datetime(dt, task["recorrencia"])
                        if next_dt:
                            new_task = task.copy()
                            new_task["data_hora"] = next_dt.strftime(BR_DATETIME_FORMAT)
                            new_task["status"] = "Pendente"
                            # Remove campos específicos de tarefa concluída
                            if "data_conclusao" in new_task:
                                del new_task["data_conclusao"]
                            self.data["tasks"].append(new_task)
                    except Exception as e:
                        print(f"Erro ao criar próxima tarefa: {e}")

                break

        save_data(self.data)
        self.refresh_table()
        self.refresh_completed_table()
        messagebox.showinfo("Sucesso", "Tarefa marcada como concluída e movida para serviços realizados.")

    def delete_task(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Erro", "Selecione uma tarefa para excluir.")
            return
        if not messagebox.askyesno("Confirmar", "Tem certeza que deseja excluir esta tarefa?"):
            return

        item = self.tree.item(selected[0])
        cliente, _, descricao, data, horario, _, _ = item["values"]

        # Remove a tarefa da lista
        self.data["tasks"] = [t for t in self.data["tasks"] if not (
                t["cliente"] == cliente and
                t["descricao"] == descricao and
                t.get("data_hora", "").startswith(data)
        )]

        save_data(self.data)
        self.refresh_table()
        messagebox.showinfo("Sucesso", "Tarefa excluída com sucesso.")

    def delete_completed_task(self):
        """Exclui um serviço realizado"""
        selected = self.completed_tree.selection()
        if not selected:
            messagebox.showwarning("Erro", "Selecione um serviço para excluir.")
            return
        if not messagebox.askyesno("Confirmar", "Tem certeza que deseja excluir este serviço realizado?"):
            return

        item = self.completed_tree.item(selected[0])
        cliente, _, descricao, data, horario, _, _ = item["values"]

        # Remove o serviço da lista de concluídos
        self.data["completed_tasks"] = [t for t in self.data["completed_tasks"] if not (
                t["cliente"] == cliente and
                t["descricao"] == descricao and
                t.get("data_hora", "").startswith(data)
        )]

        save_data(self.data)
        self.refresh_completed_table()
        messagebox.showinfo("Sucesso", "Serviço excluído com sucesso.")


# ----------------- MAIN -----------------
if __name__ == "__main__":
    try:
        root = tk.Tk()
        app = AgendaApp(root)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Erro", f"Falha ao iniciar o programa: {str(e)}")