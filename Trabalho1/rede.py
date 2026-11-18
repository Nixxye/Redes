import socket

import protocolo as proto

BUFFER_RECEPCAO = 4 * 1024 * 1024


class SocketUDP:
    def __init__(self, porta=0, timeout=None, buffer_recepcao=None):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        if buffer_recepcao:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, buffer_recepcao)
        self.sock.bind(("0.0.0.0", porta))
        if timeout is not None:
            self.sock.settimeout(timeout)

    def enviar(self, tipo, destino, seq=0, payload=b""):
        return self.sock.sendto(proto.empacotar(tipo, seq, payload), destino)

    def receber(self, origem_esperada=None):
        dados, origem = self.sock.recvfrom(proto.TAM_BUFFER)
        if origem_esperada is not None and origem != origem_esperada:
            return None
        try:
            cab, payload = proto.desempacotar(dados)
        except proto.PacoteInvalido:
            return None
        return cab, payload, origem

    def fechar(self):
        self.sock.close()


def pedir_com_retentativa(sock, tipo, destino, tipos_ok, payload=b""):
    contador = 0
    while contador < proto.MAX_TENTATIVAS:
        contador += 1
        sock.enviar(tipo, destino, payload=payload)
        try:
            while True:
                r = sock.receber()
                if r is not None and r[0].tipo in tipos_ok:
                    return r
        except (TimeoutError, ConnectionResetError):
            continue
    return None
