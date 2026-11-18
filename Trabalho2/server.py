import hashlib
import os
import socket
import sys
import threading

from protocolo import CABECALHO, CHUNK, ConexaoTCP

HOST = "0.0.0.0"
PORTA = 5000
PASTA = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arquivos"))

clientes = {}
trava_clientes = threading.Lock()


def caminho_seguro(nome):
    if not nome or "\x00" in nome:
        return None
    caminho = os.path.realpath(os.path.join(PASTA, nome))
    if os.path.commonpath([PASTA, caminho]) != PASTA:
        return None
    if not os.path.isfile(caminho):
        return None
    return caminho


def calcular_sha256(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        while True:
            bloco = f.read(CHUNK)
            if not bloco:
                break
            h.update(bloco)
    return h.hexdigest()


def broadcast(texto, origem=None):
    with trava_clientes:
        destinos = [c for c in clientes.values() if c is not origem]
    for c in destinos:
        try:
            c.enviar_mensagem("CHAT " + texto)
        except OSError:
            pass


class ConexaoCliente(ConexaoTCP):
    def __init__(self, sock, endereco):
        super().__init__(sock)
        self.nome = f"{endereco[0]}:{endereco[1]}"

    def enviar_arquivo(self, nome):
        caminho = caminho_seguro(nome)
        if caminho is None:
            self.enviar_mensagem("ERRO arquivo inexistente ou acesso negado")
            return
        tamanho = os.path.getsize(caminho)
        sha = calcular_sha256(caminho)
        cmd = f"OK {sha} {os.path.basename(caminho)}".encode("utf-8")
        with self.trava_envio:
            self.sock.sendall(CABECALHO.pack(len(cmd), tamanho) + cmd)
            with open(caminho, "rb") as f:
                while True:
                    bloco = f.read(CHUNK)
                    if not bloco:
                        break
                    self.sock.sendall(bloco)

    def atender(self):
        print(f"[+] {self.nome} conectado")
        try:
            while True:
                comando, _ = self.receber_mensagem()
                acao, _, argumento = comando.partition(" ")
                acao = acao.upper()
                if acao == "SAIR":
                    break
                elif acao == "ARQUIVO":
                    self.enviar_arquivo(argumento)
                elif acao == "CHAT":
                    print(f"[chat {self.nome}] {argumento}")
                    broadcast(f"{self.nome}: {argumento}", origem=self)
                else:
                    self.enviar_mensagem("ERRO comando desconhecido")
        except (ConnectionError, OSError):
            pass
        finally:
            with trava_clientes:
                clientes.pop(self.sock, None)
            self.fechar()
            print(f"[-] {self.nome} desconectado")


def teclado_servidor():
    for linha in sys.stdin:
        linha = linha.strip()
        if linha:
            broadcast("[servidor] " + linha)


def main():
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    servidor.bind((HOST, PORTA))
    servidor.listen()
    print(f"Servidor TCP em {HOST}:{PORTA}, servindo {PASTA}")
    threading.Thread(target=teclado_servidor, daemon=True).start()
    while True:
        sock, endereco = servidor.accept()
        conn = ConexaoCliente(sock, endereco)
        with trava_clientes:
            clientes[sock] = conn
        threading.Thread(target=conn.atender, daemon=True).start()


if __name__ == "__main__":
    main()
