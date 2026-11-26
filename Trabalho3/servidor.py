import os
import socket
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from Trabalho2.protocolo import ConexaoTCP, CHUNK

HOST = "0.0.0.0"
PORTA = 8080
RAIZ = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "www"))

TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript",
    ".txt": "text/plain; charset=utf-8",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".ico": "image/x-icon",
}

ERRO_404 = b"<html><head><title>404</title></head><body><h1>404 - Nao encontrado</h1></body></html>"
ERRO_403 = b"<html><head><title>403</title></head><body><h1>403 - Acesso negado</h1></body></html>"


def caminho_seguro(nome):
    if not nome or "\x00" in nome:
        return None
    destino = os.path.realpath(os.path.join(RAIZ, nome))
    if os.path.commonpath([RAIZ, destino]) != RAIZ:
        return None
    return destino


def tipo_conteudo(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    return TIPOS.get(ext, "application/octet-stream")


class ConexaoHTTP(ConexaoTCP):
    def __init__(self, sock, endereco):
        super().__init__(sock)
        self.endereco = endereco

    def ler_requisicao(self):
        dados = b""
        while b"\r\n\r\n" not in dados:
            parte = self.sock.recv(CHUNK)
            if not parte:
                return None
            dados += parte
        return dados.split(b"\r\n", 1)[0].decode("utf-8", "replace")

    def responder(self, status, tipo, corpo):
        cabecalho = (
            "HTTP/1.1 " + status + "\r\n"
            "Server: MeuServidorSocket/1.0\r\n"
            "Content-Type: " + tipo + "\r\n"
            "Content-Length: " + str(len(corpo)) + "\r\n"
            "Connection: close\r\n"
            "\r\n"
        ).encode("utf-8")
        with self.trava_envio:
            self.sock.sendall(cabecalho + corpo)

    def atender(self):
        try:
            linha = self.ler_requisicao()
            if not linha:
                return
            partes = linha.split()
            if len(partes) < 2:
                return
            metodo, caminho_url = partes[0], partes[1]
            print("[" + self.endereco[0] + ":" + str(self.endereco[1]) + "] " + metodo + " " + caminho_url)
            nome = caminho_url.split("?", 1)[0].lstrip("/")
            if nome == "":
                nome = "index.html"
            destino = caminho_seguro(nome)
            if destino is None:
                self.responder("403 Forbidden", "text/html; charset=utf-8", ERRO_403)
                return
            if not os.path.isfile(destino):
                self.responder("404 Not Found", "text/html; charset=utf-8", ERRO_404)
                return
            with open(destino, "rb") as f:
                corpo = f.read()
            self.responder("200 OK", tipo_conteudo(destino), corpo)
        except (ConnectionError, OSError):
            pass
        finally:
            self.fechar()


def main():
    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    servidor.bind((HOST, PORTA))
    servidor.listen()
    print("Servidor HTTP em http://" + HOST + ":" + str(PORTA) + "/ servindo " + RAIZ)
    while True:
        sock, endereco = servidor.accept()
        conn = ConexaoHTTP(sock, endereco)
        threading.Thread(target=conn.atender, daemon=True).start()


if __name__ == "__main__":
    main()
