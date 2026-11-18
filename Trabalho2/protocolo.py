import struct
import threading

CHUNK = 4096
CABECALHO = struct.Struct("!II")


class ConexaoTCP:
    def __init__(self, sock):
        self.sock = sock
        self.trava_envio = threading.Lock()

    def receber_exato(self, n):
        partes = []
        while n > 0:
            parte = self.sock.recv(min(n, CHUNK))
            if not parte:
                raise ConnectionError
            partes.append(parte)
            n -= len(parte)
        return b"".join(partes)

    def receber_cabecalho(self):
        return CABECALHO.unpack(self.receber_exato(CABECALHO.size))

    def receber_mensagem(self):
        tam_cmd, tam_dados = self.receber_cabecalho()
        comando = self.receber_exato(tam_cmd).decode("utf-8")
        dados = self.receber_exato(tam_dados)
        return comando, dados

    def enviar_mensagem(self, comando, dados=b""):
        cmd = comando.encode("utf-8")
        with self.trava_envio:
            self.sock.sendall(CABECALHO.pack(len(cmd), len(dados)) + cmd + dados)

    def fechar(self):
        self.sock.close()
