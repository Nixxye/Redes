import hashlib
import os
import queue
import socket
import sys
import threading

from protocolo import CHUNK, ConexaoTCP

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORTA = int(sys.argv[2]) if len(sys.argv) > 2 else 5000
PASTA_DOWNLOAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")


class Cliente(ConexaoTCP):
    def __init__(self, sock):
        super().__init__(sock)
        self.respostas = queue.Queue()

    def baixar_arquivo(self, comando, tam_dados):
        _, sha_servidor, nome = comando.split(" ", 2)
        os.makedirs(PASTA_DOWNLOAD, exist_ok=True)
        destino = os.path.join(PASTA_DOWNLOAD, os.path.basename(nome))
        h = hashlib.sha256()
        restante = tam_dados
        with open(destino, "wb") as f:
            while restante > 0:
                bloco = self.sock.recv(min(restante, CHUNK))
                if not bloco:
                    raise ConnectionError
                f.write(bloco)
                h.update(bloco)
                restante -= len(bloco)
        if h.hexdigest() == sha_servidor:
            self.respostas.put(f"Arquivo salvo em {destino} | SHA-256 OK ({sha_servidor})")
        else:
            self.respostas.put(f"SHA-256 DIVERGENTE! esperado {sha_servidor}, calculado {h.hexdigest()}")

    def thread_receptora(self):
        try:
            while True:
                tam_cmd, tam_dados = self.receber_cabecalho()
                comando = self.receber_exato(tam_cmd).decode("utf-8")
                if comando.startswith("OK "):
                    self.baixar_arquivo(comando, tam_dados)
                else:
                    self.receber_exato(tam_dados)
                    if comando.startswith("CHAT "):
                        print("\n[chat] " + comando[5:])
                    else:
                        self.respostas.put(comando)
        except (ConnectionError, OSError):
            self.respostas.put(None)

    def menu(self):
        threading.Thread(target=self.thread_receptora, daemon=True).start()
        try:
            while True:
                opcao = input("\n[1] Arquivo  [2] Chat  [3] Sair > ").strip()
                if opcao == "1":
                    nome = input("Nome do arquivo: ").strip()
                    self.enviar_mensagem("ARQUIVO " + nome)
                    resposta = self.respostas.get()
                    if resposta is None:
                        print("Conexão encerrada pelo servidor")
                        break
                    print(resposta)
                elif opcao == "2":
                    self.enviar_mensagem("CHAT " + input("Mensagem: "))
                elif opcao == "3":
                    self.enviar_mensagem("SAIR")
                    break
        except (EOFError, KeyboardInterrupt, OSError):
            pass
        finally:
            self.fechar()


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORTA))
    Cliente(sock).menu()


if __name__ == "__main__":
    main()
